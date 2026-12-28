#include <furi.h>
#include <gui/gui.h>
#include <gui/view.h>
#include <gui/view_dispatcher.h>
#include <loader/loader.h>

#include "delapp_view.h"

#define VIEW_ID        0
#define TICK_MS        150
#define WORKER_STACK   (4 * 1024)
#define EVENT_JOB_DONE 1

typedef enum {
    DelAppJobScan,
    DelAppJobInspect,
    DelAppJobUninstall,
} DelAppJob;

typedef struct {
    Storage* storage;
    ViewDispatcher* view_dispatcher;
    View* view;
    FuriString* own_path;

    // The card is only touched by the worker. While it runs the screen is Busy, and neither
    // drawing nor input looks at the fields below or at the list.
    FuriThread* worker;
    bool worker_running;
    DelAppJob job;
    DelAppList scanned;
    DelAppModel* model;
    bool with_data;
    bool scan_complete;
    DelAppResult result;
    volatile size_t found;
    volatile bool cancel;
    bool exit_on_message;
} DelApp;

static int32_t delapp_worker(void* context) {
    DelApp* app = context;
    DelAppModel* model = app->model;

    switch(app->job) {
    case DelAppJobScan:
        app->scan_complete = delapp_list_scan(
            &app->scanned,
            app->storage,
            furi_string_get_cstr(app->own_path),
            &app->found,
            &app->cancel);
        break;
    case DelAppJobInspect:
        delapp_inspect(&model->list, model->selected, app->storage, &model->info);
        break;
    case DelAppJobUninstall:
        app->result = delapp_uninstall(
            model->list.items[model->selected], &model->info, app->storage, app->with_data);
        break;
    }

    view_dispatcher_send_custom_event(app->view_dispatcher, EVENT_JOB_DONE);
    return 0;
}

static void delapp_show(DelApp* app, DelAppScreen screen, const char* title, const char* text) {
    with_view_model(
        app->view,
        DelAppModel * model,
        {
            model->screen = screen;
            model->title = title;
            model->text = text;
            model->scroll = 0;
            model->found = 0;
        },
        true);
}

static void delapp_start_job(DelApp* app, DelAppJob job, const char* title) {
    furi_check(!app->worker_running);
    delapp_show(app, DelAppScreenBusy, title, NULL);
    app->job = job;
    app->found = 0;
    app->worker_running = true;
    furi_thread_start(app->worker);
}

static void delapp_show_list(DelApp* app) {
    if(app->model->list.count) {
        delapp_show(app, DelAppScreenList, NULL, NULL);
    } else {
        app->exit_on_message = true;
        delapp_show(app, DelAppScreenMessage, "DelApp", "Zadne aplikace\nk odinstalovani.");
    }
}

static void delapp_select(DelAppModel* model, size_t index) {
    model->selected = index;
    model->scroll = 0;
    if(index < model->top) model->top = index;
    if(index >= model->top + DELAPP_ROWS) model->top = index - DELAPP_ROWS + 1;
    // Do not leave empty rows at the end while there are items above
    const size_t count = model->list.count;
    const size_t last_top = count > DELAPP_ROWS ? count - DELAPP_ROWS : 0;
    if(model->top > last_top) model->top = last_top;
}

static void delapp_scan_done(DelApp* app) {
    with_view_model(
        app->view,
        DelAppModel * model,
        {
            model->list = app->scanned;
            delapp_select(model, 0);
        },
        false);
    memset(&app->scanned, 0, sizeof(app->scanned));

    if(app->cancel) {
        view_dispatcher_stop(app->view_dispatcher);
    } else if(app->scan_complete) {
        delapp_show_list(app);
    } else {
        app->exit_on_message = true;
        delapp_show(
            app, DelAppScreenMessage, "Chyba SD karty", "Slozku s aplikacemi\nnejde precist.");
    }
}

static void delapp_uninstall_done(DelApp* app) {
    if(app->result == DelAppResultFailed) {
        delapp_show(
            app,
            DelAppScreenMessage,
            "Nejde smazat",
            "Aplikace zustala na karte,\nnic se nezmenilo.");
        return;
    }

    with_view_model(
        app->view,
        DelAppModel * model,
        {
            delapp_list_remove(&model->list, model->selected);
            const size_t count = model->list.count;
            delapp_select(model, count && model->selected >= count ? count - 1 : model->selected);
        },
        false);

    if(app->result == DelAppResultOk) {
        delapp_show(app, DelAppScreenMessage, "Hotovo", "Aplikace je smazana.");
    } else {
        delapp_show(
            app,
            DelAppScreenMessage,
            "Smazano jen zcasti",
            "Aplikace je pryc, ale cast\njejich souboru zustala.");
    }
}

static bool delapp_custom_event(void* context, uint32_t event) {
    DelApp* app = context;
    if(event != EVENT_JOB_DONE) return false;

    furi_thread_join(app->worker);
    app->worker_running = false;
    switch(app->job) {
    case DelAppJobScan:
        delapp_scan_done(app);
        break;
    case DelAppJobInspect:
        delapp_show(app, DelAppScreenDetail, NULL, NULL);
        break;
    case DelAppJobUninstall:
        delapp_uninstall_done(app);
        break;
    }
    return true;
}

static void delapp_tick(void* context) {
    DelApp* app = context;
    with_view_model(
        app->view,
        DelAppModel * model,
        {
            model->scroll++;
            if(app->worker_running && app->job == DelAppJobScan) model->found = app->found;
        },
        true);
}

static void delapp_list_input(DelApp* app, InputKey key) {
    if(key == InputKeyOk) {
        delapp_start_job(app, DelAppJobInspect, "Pocitam velikost...");
        return;
    }

    with_view_model(
        app->view,
        DelAppModel * model,
        {
            const size_t count = model->list.count;
            const size_t selected = model->selected;
            if(key == InputKeyUp) {
                delapp_select(model, selected ? selected - 1 : count - 1);
            } else if(key == InputKeyDown) {
                delapp_select(model, selected + 1 < count ? selected + 1 : 0);
            } else if(key == InputKeyLeft) {
                delapp_select(model, selected > DELAPP_ROWS ? selected - DELAPP_ROWS : 0);
            } else if(key == InputKeyRight) {
                delapp_select(model, MIN(selected + DELAPP_ROWS, count - 1));
            }
        },
        true);
}

static void delapp_uninstall_start(DelApp* app, bool with_data) {
    app->with_data = with_data;
    delapp_start_job(app, DelAppJobUninstall, "Mazu...");
}

// Runs in the app thread, like the custom event and the tick
static bool delapp_input(InputEvent* event, void* context) {
    DelApp* app = context;
    const DelAppScreen screen = app->model->screen;
    const InputKey key = event->key;

    // Holding a key only moves through the list, it never confirms anything
    const bool repeat = event->type == InputTypeRepeat && screen == DelAppScreenList &&
                        key != InputKeyOk && key != InputKeyBack;
    if(event->type != InputTypeShort && !repeat) return true;

    switch(screen) {
    case DelAppScreenBusy:
        if(key == InputKeyBack && app->job == DelAppJobScan) app->cancel = true;
        break;
    case DelAppScreenList:
        if(key == InputKeyBack) {
            view_dispatcher_stop(app->view_dispatcher);
        } else {
            delapp_list_input(app, key);
        }
        break;
    case DelAppScreenDetail:
        if(key == InputKeyBack || key == InputKeyLeft) {
            delapp_show_list(app);
        } else if(key == InputKeyRight) {
            if(app->model->info.has_data) {
                delapp_show(app, DelAppScreenAskData, NULL, NULL);
            } else {
                delapp_uninstall_start(app, false);
            }
        }
        break;
    case DelAppScreenAskData:
        // Pressing Right twice by accident keeps the data
        if(key == InputKeyBack) {
            delapp_show(app, DelAppScreenDetail, NULL, NULL);
        } else if(key == InputKeyLeft) {
            delapp_uninstall_start(app, true);
        } else if(key == InputKeyRight) {
            delapp_uninstall_start(app, false);
        }
        break;
    case DelAppScreenMessage:
        if(key == InputKeyOk || key == InputKeyBack) {
            if(app->exit_on_message) {
                view_dispatcher_stop(app->view_dispatcher);
            } else {
                delapp_show_list(app);
            }
        }
        break;
    }
    return true;
}

static DelApp* delapp_alloc(void) {
    DelApp* app = malloc(sizeof(DelApp));
    app->storage = furi_record_open(RECORD_STORAGE);

    app->own_path = furi_string_alloc();
    Loader* loader = furi_record_open(RECORD_LOADER);
    if(!loader_get_application_launch_path(loader, app->own_path)) {
        furi_string_reset(app->own_path);
    }
    furi_record_close(RECORD_LOADER);

    app->view = view_alloc();
    view_allocate_model(app->view, ViewModelTypeLocking, sizeof(DelAppModel));
    // Only the app thread writes to the model, so it may read it without the lock
    app->model = view_get_model(app->view);
    view_commit_model(app->view, false);
    view_set_context(app->view, app);
    view_set_draw_callback(app->view, delapp_view_draw);
    view_set_input_callback(app->view, delapp_input);

    app->view_dispatcher = view_dispatcher_alloc();
    view_dispatcher_set_event_callback_context(app->view_dispatcher, app);
    view_dispatcher_set_custom_event_callback(app->view_dispatcher, delapp_custom_event);
    view_dispatcher_set_tick_event_callback(app->view_dispatcher, delapp_tick, TICK_MS);
    view_dispatcher_add_view(app->view_dispatcher, VIEW_ID, app->view);

    app->worker = furi_thread_alloc_ex("DelAppWorker", WORKER_STACK, delapp_worker, app);
    return app;
}

static void delapp_free(DelApp* app) {
    // "loader close" can end the app in the middle of a scan
    app->cancel = true;
    furi_thread_join(app->worker);
    furi_thread_free(app->worker);

    view_dispatcher_remove_view(app->view_dispatcher, VIEW_ID);
    view_dispatcher_free(app->view_dispatcher);

    delapp_list_clear(&app->model->list);
    delapp_list_clear(&app->scanned);
    view_free(app->view);

    furi_string_free(app->own_path);
    furi_record_close(RECORD_STORAGE);
    free(app);
}

int32_t delapp_app(void* p) {
    UNUSED(p);
    DelApp* app = delapp_alloc();

    Gui* gui = furi_record_open(RECORD_GUI);
    view_dispatcher_attach_to_gui(app->view_dispatcher, gui, ViewDispatcherTypeFullscreen);
    view_dispatcher_switch_to_view(app->view_dispatcher, VIEW_ID);

    if(storage_sd_status(app->storage) == FSE_OK) {
        delapp_start_job(app, DelAppJobScan, "Hledam aplikace...");
    } else {
        app->exit_on_message = true;
        delapp_show(
            app, DelAppScreenMessage, "Neni SD karta", "Vloz kartu a spust\nDelApp znovu.");
    }
    view_dispatcher_run(app->view_dispatcher);

    delapp_free(app);
    furi_record_close(RECORD_GUI);
    return 0;
}
