#include "delapp_storage.h"

#include <loader/firmware_api/firmware_api.h>
#include <toolbox/dir_walk.h>
#include <toolbox/path.h>
#include <toolbox/stream/file_stream.h>

#define TAG "DelApp"

#define FAP_EXTENSION   ".fap"
#define NAME_BUFFER_LEN 256

// Settings and the JS runner: the firmware starts these by path
#define SYSTEM_FOLDER "assets/"

// Main menu entries that live on the card (FlipperAppType.MENUEXTERNAL). Without the file the
// menu entry stays and only reports an error, until the next firmware update restores it.
static const char* const system_apps[] = {
    "GPIO/gpio.fap",
    "Infrared/infrared.fap",
    "NFC/nfc.fap",
    "RFID/lfrfid.fap",
    "Tools/clock.fap",
    "USB/bad_usb.fap",
    "USB/u2f.fap",
    "iButton/ibutton.fap",
};

// Folders in apps_data that belong to the firmware, whatever a .fap of that name may think
static const char* const system_data[] = {
    "bad_usb",
    "cli",
    "clock",
    "gpio",
    "ibutton",
    "infrared",
    "js_app",
    "lfrfid",
    "loader",
    "nfc",
    "subghz",
    "u2f",
};

static bool delapp_is_system_app(const char* path) {
    if(strncasecmp(path, SYSTEM_FOLDER, strlen(SYSTEM_FOLDER)) == 0) return true;
    for(size_t i = 0; i < COUNT_OF(system_apps); i++) {
        if(strcasecmp(path, system_apps[i]) == 0) return true;
    }
    return false;
}

static void delapp_item_free(DelAppItem* item) {
    free(item->path);
    free(item->name);
    free(item);
}

void delapp_list_clear(DelAppList* list) {
    for(size_t i = 0; i < list->count; i++) {
        delapp_item_free(list->items[i]);
    }
    free(list->items);
    memset(list, 0, sizeof(DelAppList));
}

void delapp_list_remove(DelAppList* list, size_t index) {
    furi_check(index < list->count);
    delapp_item_free(list->items[index]);
    list->count--;
    memmove(
        &list->items[index], &list->items[index + 1], (list->count - index) * sizeof(DelAppItem*));
}

static void delapp_list_push(DelAppList* list, DelAppItem* item) {
    if(list->count == list->capacity) {
        list->capacity += 32;
        list->items = realloc(list->items, list->capacity * sizeof(DelAppItem*)); //-V701
    }
    list->items[list->count++] = item;
}

static int delapp_item_compare(const DelAppItem* a, const DelAppItem* b) {
    int order = strcasecmp(a->name, b->name);
    return order ? order : strcasecmp(a->path, b->path);
}

// qsort() is not exported to external apps
static void delapp_list_sort(DelAppList* list) {
    for(size_t gap = list->count / 2; gap > 0; gap /= 2) {
        for(size_t i = gap; i < list->count; i++) {
            DelAppItem* item = list->items[i];
            size_t j = i;
            while(j >= gap && delapp_item_compare(list->items[j - gap], item) > 0) {
                list->items[j] = list->items[j - gap];
                j -= gap;
            }
            list->items[j] = item;
        }
    }
}

static bool delapp_scan_filter(const char* name, FileInfo* file_info, void* context) {
    UNUSED(context);
    // Hidden files are not apps: "._x.fap" is macOS metadata, and ".fap" has no name, so its
    // data folder would be the whole apps_data
    if(file_info_is_dir(file_info) || name[0] == '.') return false;

    const size_t length = strlen(name);
    const size_t extension = strlen(FAP_EXTENSION);
    return length > extension && strcasecmp(name + length - extension, FAP_EXTENSION) == 0;
}

static DelAppItem* delapp_item_load(Storage* storage, const char* full_path, uint32_t size) {
    DelAppItem* item = malloc(sizeof(DelAppItem));
    item->path = strdup(full_path + strlen(DELAPP_APPS_PATH "/"));
    item->size = size;

    FlipperApplication* app = flipper_application_alloc(storage, firmware_api_interface);
    switch(flipper_application_preload_manifest(app, full_path)) {
    case FlipperApplicationPreloadStatusSuccess:
        item->state = DelAppStateOk;
        break;
    case FlipperApplicationPreloadStatusApiTooOld:
    case FlipperApplicationPreloadStatusApiTooNew:
    case FlipperApplicationPreloadStatusTargetMismatch:
        // The manifest itself was read and is valid
        item->state = DelAppStateIncompatible;
        break;
    default:
        item->state = DelAppStateBroken;
        break;
    }

    if(item->state != DelAppStateBroken) {
        const FlipperApplicationManifest* manifest = flipper_application_get_manifest(app);
        char name[FAP_MANIFEST_MAX_APP_NAME_LENGTH + 1];
        strlcpy(name, manifest->name, sizeof(name));
        if(name[0] != '\0') item->name = strdup(name);
        item->has_icon = manifest->has_icon;
        memcpy(item->icon, manifest->icon, sizeof(item->icon));
    }
    flipper_application_free(app);

    if(!item->name) {
        FuriString* name = furi_string_alloc();
        path_extract_filename_no_ext(full_path, name);
        item->name = strdup(furi_string_get_cstr(name));
        furi_string_free(name);
    }
    return item;
}

bool delapp_list_scan(
    DelAppList* list,
    Storage* storage,
    const char* skip_path,
    volatile size_t* found,
    const volatile bool* cancel) {
    delapp_list_clear(list);
    *found = 0;
    if(!storage_dir_exists(storage, DELAPP_APPS_PATH)) return true;

    DirWalk* walk = dir_walk_alloc(storage);
    dir_walk_set_filter_cb(walk, delapp_scan_filter, NULL);
    FuriString* path = furi_string_alloc();
    FileInfo file_info;

    DirWalkResult result = DirWalkError;
    if(dir_walk_open(walk, DELAPP_APPS_PATH)) {
        while(!*cancel) {
            result = dir_walk_read(walk, path, &file_info);
            if(result != DirWalkOK) break;

            const char* full_path = furi_string_get_cstr(path);
            if(strcasecmp(full_path, skip_path) == 0) continue;
            if(delapp_is_system_app(full_path + strlen(DELAPP_APPS_PATH "/"))) continue;

            delapp_list_push(list, delapp_item_load(storage, full_path, file_info.size));
            *found = list->count;
        }
    }

    furi_string_free(path);
    dir_walk_free(walk);

    delapp_list_sort(list);
    return result == DirWalkLast;
}

/** The name the firmware uses for the app's data and assets folders */
static void delapp_item_get_id(const DelAppItem* item, FuriString* id) {
    path_extract_filename_no_ext(item->path, id);
    // Everything below apps_data/<id> gets removed, so an empty id must never get this far
    furi_check(!furi_string_empty(id) && furi_string_get_char(id, 0) != '.');
}

static bool delapp_owns_folders(const DelAppList* list, size_t index, const FuriString* id) {
    for(size_t i = 0; i < COUNT_OF(system_data); i++) {
        if(strcasecmp(furi_string_get_cstr(id), system_data[i]) == 0) return false;
    }

    bool owns = true;
    FuriString* other = furi_string_alloc();
    for(size_t i = 0; i < list->count && owns; i++) {
        if(i == index) continue;
        path_extract_filename_no_ext(list->items[i]->path, other);
        owns = strcasecmp(furi_string_get_cstr(other), furi_string_get_cstr(id)) != 0;
    }
    furi_string_free(other);
    return owns;
}

static uint64_t delapp_dir_size(Storage* storage, const char* path) {
    if(!storage_dir_exists(storage, path)) return 0;

    uint64_t size = 0;
    DirWalk* walk = dir_walk_alloc(storage);
    if(dir_walk_open(walk, path)) {
        FileInfo file_info;
        while(dir_walk_read(walk, NULL, &file_info) == DirWalkOK) {
            if(!file_info_is_dir(&file_info)) size += file_info.size;
        }
    }
    dir_walk_free(walk);
    return size;
}

void delapp_inspect(const DelAppList* list, size_t index, Storage* storage, DelAppInfo* info) {
    furi_check(index < list->count);
    const DelAppItem* item = list->items[index];
    memset(info, 0, sizeof(DelAppInfo));
    info->app_size = item->size;

    FuriString* id = furi_string_alloc();
    delapp_item_get_id(item, id);
    info->owns_folders = delapp_owns_folders(list, index, id);
    if(info->owns_folders) {
        FuriString* path =
            furi_string_alloc_printf("%s/%s", DELAPP_ASSETS_PATH, furi_string_get_cstr(id));
        info->app_size += delapp_dir_size(storage, furi_string_get_cstr(path));

        furi_string_printf(path, "%s/%s", DELAPP_DATA_PATH, furi_string_get_cstr(id));
        info->has_data = storage_dir_exists(storage, furi_string_get_cstr(path));
        info->data_size = delapp_dir_size(storage, furi_string_get_cstr(path));
        furi_string_free(path);
    }
    furi_string_free(id);
}

// storage_simply_remove_recursive() crashes the Flipper when a file cannot be removed
static bool delapp_remove_dir(Storage* storage, const char* path) {
    if(!storage_dir_exists(storage, path)) return true;

    File* dir = storage_file_alloc(storage);
    FuriString* current = furi_string_alloc_set(path);
    FuriString* file = furi_string_alloc();
    char* name = malloc(NAME_BUFFER_LEN);
    bool success = true;
    bool done = false;

    while(success && !done) {
        bool go_deeper = false;
        FileInfo file_info;

        success = storage_dir_open(dir, furi_string_get_cstr(current));
        while(success && storage_dir_read(dir, &file_info, name, NAME_BUFFER_LEN)) {
            if(file_info_is_dir(&file_info)) {
                furi_string_cat_printf(current, "/%s", name);
                go_deeper = true;
                break;
            }
            furi_string_printf(file, "%s/%s", furi_string_get_cstr(current), name);
            success = storage_simply_remove(storage, furi_string_get_cstr(file));
        }
        storage_dir_close(dir);
        if(!success || go_deeper) continue;

        // Empty by now: remove it and go on in its parent
        success = storage_simply_remove(storage, furi_string_get_cstr(current));
        if(furi_string_equal(current, path)) {
            done = true;
        } else {
            furi_string_left(current, furi_string_search_rchar(current, '/'));
        }
    }

    if(!success) FURI_LOG_E(TAG, "Cannot remove %s", furi_string_get_cstr(current));
    free(name);
    furi_string_free(file);
    furi_string_free(current);
    storage_file_free(dir);
    return success;
}

/** Remove the record phone apps keep on the card, or they would go on listing the app */
static bool delapp_remove_manifest(Storage* storage, const char* id, const char* app_path) {
    FuriString* path = furi_string_alloc_printf("%s/%s.fim", DELAPP_MANIFESTS_PATH, id);
    FuriString* line = furi_string_alloc();
    FuriString* expected = furi_string_alloc_printf("Path: %s", app_path);
    Stream* stream = file_stream_alloc(storage);
    bool matches = false;

    if(file_stream_open(stream, furi_string_get_cstr(path), FSAM_READ, FSOM_OPEN_EXISTING)) {
        while(!matches && stream_read_line(stream, line)) {
            furi_string_trim(line, " \r\n\t");
            matches = furi_string_cmpi(line, expected) == 0;
        }
    }
    file_stream_close(stream);
    stream_free(stream);

    const bool success = !matches || storage_simply_remove(storage, furi_string_get_cstr(path));
    furi_string_free(expected);
    furi_string_free(line);
    furi_string_free(path);
    return success;
}

DelAppResult delapp_uninstall(
    const DelAppItem* item,
    const DelAppInfo* info,
    Storage* storage,
    bool with_data) {
    FuriString* path = furi_string_alloc_printf("%s/%s", DELAPP_APPS_PATH, item->path);
    FuriString* id = furi_string_alloc();
    delapp_item_get_id(item, id);
    DelAppResult result = DelAppResultFailed;

    // The app goes first: if that fails, its data must stay
    if(storage_simply_remove(storage, furi_string_get_cstr(path))) {
        bool success =
            delapp_remove_manifest(storage, furi_string_get_cstr(id), furi_string_get_cstr(path));
        if(info->owns_folders) {
            furi_string_printf(path, "%s/%s", DELAPP_ASSETS_PATH, furi_string_get_cstr(id));
            success &= delapp_remove_dir(storage, furi_string_get_cstr(path));
            if(with_data) {
                furi_string_printf(path, "%s/%s", DELAPP_DATA_PATH, furi_string_get_cstr(id));
                success &= delapp_remove_dir(storage, furi_string_get_cstr(path));
            }
        }
        result = success ? DelAppResultOk : DelAppResultPartial;
    }

    furi_string_free(id);
    furi_string_free(path);
    return result;
}
