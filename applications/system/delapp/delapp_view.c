#include "delapp_view.h"

#include <gui/elements.h>

#define ROW_HEIGHT  12
#define LIST_TOP    16
#define ICON_SIZE   10
#define TEXT_X      15
#define SCROLL_WAIT 5

static void delapp_format_size(char* buffer, size_t length, uint64_t size) {
    if(size < 1024) {
        snprintf(buffer, length, "%lu B", (uint32_t)size);
    } else if(size < 1024 * 1024) {
        snprintf(buffer, length, "%lu kB", (uint32_t)((size + 512) / 1024));
    } else {
        const uint32_t tenths = (uint32_t)((size * 10 + 512 * 1024) / (1024 * 1024));
        snprintf(buffer, length, "%lu.%lu MB", tenths / 10, tenths % 10);
    }
}

static size_t delapp_scroll(const DelAppModel* model) {
    return model->scroll > SCROLL_WAIT ? model->scroll - SCROLL_WAIT : 0;
}

static void delapp_draw_title(Canvas* canvas, const DelAppModel* model, const char* title) {
    canvas_set_font(canvas, FontPrimary);
    elements_scrollable_text_line_str(
        canvas, 2, 10, 124, title, delapp_scroll(model), false, false);
    canvas_draw_line(canvas, 0, 13, 127, 13);
    canvas_set_font(canvas, FontSecondary);
}

static void delapp_draw_busy(Canvas* canvas, const DelAppModel* model) {
    canvas_set_font(canvas, FontPrimary);
    canvas_draw_str_aligned(canvas, 64, 26, AlignCenter, AlignCenter, model->title);
    if(model->found) {
        char text[24];
        snprintf(text, sizeof(text), "Nalezeno: %zu", model->found);
        canvas_set_font(canvas, FontSecondary);
        canvas_draw_str_aligned(canvas, 64, 40, AlignCenter, AlignCenter, text);
    }
}

static void delapp_draw_list(Canvas* canvas, const DelAppModel* model) {
    char text[24];
    canvas_set_font(canvas, FontPrimary);
    canvas_draw_str(canvas, 2, 10, "DelApp");
    canvas_set_font(canvas, FontSecondary);
    snprintf(text, sizeof(text), "%zu/%zu", model->selected + 1, model->list.count);
    canvas_draw_str_aligned(canvas, 126, 10, AlignRight, AlignBottom, text);
    canvas_draw_line(canvas, 0, 13, 127, 13);

    for(size_t row = 0; row < DELAPP_ROWS && model->top + row < model->list.count; row++) {
        const size_t index = model->top + row;
        const DelAppItem* item = model->list.items[index];
        const int32_t y = LIST_TOP + row * ROW_HEIGHT;
        const bool selected = index == model->selected;

        if(selected) {
            elements_slightly_rounded_box(canvas, 0, y, 123, ROW_HEIGHT);
            canvas_set_color(canvas, ColorWhite);
        }
        if(item->has_icon) {
            canvas_draw_bitmap(canvas, 2, y + 1, ICON_SIZE, ICON_SIZE, item->icon);
        } else {
            canvas_draw_str(canvas, 5, y + 9, item->state == DelAppStateBroken ? "!" : "-");
        }

        delapp_format_size(text, sizeof(text), item->size);
        const size_t size_width = canvas_string_width(canvas, text);
        canvas_draw_str(canvas, 121 - size_width, y + 9, text);
        elements_scrollable_text_line_str(
            canvas,
            TEXT_X,
            y + 9,
            121 - size_width - 4 - TEXT_X,
            item->name,
            selected ? delapp_scroll(model) : 0,
            !selected,
            false);
        canvas_set_color(canvas, ColorBlack);
    }

    elements_scrollbar_pos(
        canvas, 128, LIST_TOP, DELAPP_ROWS * ROW_HEIGHT, model->selected, model->list.count);
}

static void delapp_draw_detail(Canvas* canvas, const DelAppModel* model) {
    const DelAppItem* item = model->list.items[model->selected];
    char size[16];
    char text[32];

    delapp_draw_title(canvas, model, item->name);

    const char* slash = strrchr(item->path, '/');
    canvas_draw_str(canvas, 2, 23, "Slozka:");
    char folder[64];
    snprintf(folder, sizeof(folder), "%.*s", slash ? (int)(slash - item->path) : 0, item->path);
    elements_scrollable_text_line_str(
        canvas, 35, 23, 91, slash ? folder : "apps", delapp_scroll(model), false, false);

    delapp_format_size(size, sizeof(size), model->info.app_size);
    snprintf(text, sizeof(text), "Velikost: %s", size);
    canvas_draw_str(canvas, 2, 32, text);

    if(!model->info.owns_folders) {
        // Kept, because another app or the firmware uses the same folder
        strlcpy(size, "sdilena", sizeof(size));
    } else if(model->info.has_data) {
        delapp_format_size(size, sizeof(size), model->info.data_size);
    } else {
        strlcpy(size, "zadna", sizeof(size));
    }
    snprintf(text, sizeof(text), "Data: %s", size);
    canvas_draw_str(canvas, 2, 41, text);

    if(item->state != DelAppStateOk) {
        canvas_draw_str(
            canvas,
            2,
            50,
            item->state == DelAppStateBroken ? "Poskozeny soubor" : "Pro jiny firmware");
    }

    elements_button_left(canvas, "Zpet");
    elements_button_right(canvas, "Smazat");
}

static void delapp_draw_ask_data(Canvas* canvas, const DelAppModel* model) {
    char size[16];
    char text[32];

    delapp_draw_title(canvas, model, "Smazat i data?");
    delapp_format_size(size, sizeof(size), model->info.data_size);
    snprintf(text, sizeof(text), "Ulozeno: %s", size);
    canvas_draw_str(canvas, 2, 25, text);
    canvas_draw_str(canvas, 2, 36, "Nastaveni a soubory aplikace");
    canvas_draw_str(canvas, 2, 45, "uz pak nepujde obnovit.");
    elements_button_left(canvas, "Smazat");
    elements_button_right(canvas, "Nechat");
}

static void delapp_draw_message(Canvas* canvas, const DelAppModel* model) {
    delapp_draw_title(canvas, model, model->title);
    elements_multiline_text_aligned(canvas, 64, 32, AlignCenter, AlignCenter, model->text);
    elements_button_center(canvas, "OK");
}

void delapp_view_draw(Canvas* canvas, void* context) {
    const DelAppModel* model = context;
    canvas_clear(canvas);
    canvas_set_color(canvas, ColorBlack);

    switch(model->screen) {
    case DelAppScreenBusy:
        delapp_draw_busy(canvas, model);
        break;
    case DelAppScreenList:
        delapp_draw_list(canvas, model);
        break;
    case DelAppScreenDetail:
        delapp_draw_detail(canvas, model);
        break;
    case DelAppScreenAskData:
        delapp_draw_ask_data(canvas, model);
        break;
    case DelAppScreenMessage:
        delapp_draw_message(canvas, model);
        break;
    }
}
