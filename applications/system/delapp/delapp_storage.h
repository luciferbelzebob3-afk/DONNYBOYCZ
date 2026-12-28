#pragma once

#include <furi.h>
#include <storage/storage.h>
#include <flipper_application/flipper_application.h>

#define DELAPP_APPS_PATH      EXT_PATH("apps")
#define DELAPP_DATA_PATH      EXT_PATH("apps_data")
#define DELAPP_ASSETS_PATH    EXT_PATH("apps_assets")
#define DELAPP_MANIFESTS_PATH EXT_PATH("apps_manifests")

typedef enum {
    DelAppStateOk,
    DelAppStateIncompatible, /**< Built for another firmware API or hardware target */
    DelAppStateBroken, /**< Not a readable FAP */
} DelAppState;

typedef struct {
    char* path; /**< Path inside DELAPP_APPS_PATH, e.g. "Games/snake.fap" */
    char* name; /**< Name from the manifest, or the file name when there is none */
    uint32_t size;
    DelAppState state;
    bool has_icon;
    uint8_t icon[FAP_MANIFEST_MAX_ICON_SIZE];
} DelAppItem;

typedef struct {
    DelAppItem** items;
    size_t count;
    size_t capacity;
} DelAppList;

typedef struct {
    uint64_t app_size; /**< The .fap and the assets it unpacked, always removed */
    uint64_t data_size;
    bool has_data; /**< There is a data folder that belongs to this app alone */
    bool owns_folders; /**< No other app shares the data and assets folders */
} DelAppInfo;

typedef enum {
    DelAppResultOk,
    DelAppResultFailed, /**< The .fap is still there and nothing was touched */
    DelAppResultPartial, /**< The .fap is gone, some of its files are not */
} DelAppResult;

void delapp_list_clear(DelAppList* list);

/** Take one item out of the list and free it */
void delapp_list_remove(DelAppList* list, size_t index);

/** Fill the list with the apps that can be uninstalled, sorted by name
 *
 * Apps the firmware itself needs are left out, and so is skip_path.
 *
 * @param      skip_path  Full path of the running app, or an empty string
 * @param      found      Updated with the number of apps found so far
 * @param      cancel     Set to true from another thread to stop early
 * @return     false if the card could not be read to the end
 */
bool delapp_list_scan(
    DelAppList* list,
    Storage* storage,
    const char* skip_path,
    volatile size_t* found,
    const volatile bool* cancel);

/** Find out what uninstalling the app would remove */
void delapp_inspect(const DelAppList* list, size_t index, Storage* storage, DelAppInfo* info);

/** Uninstall the app. The list itself is not changed. */
DelAppResult delapp_uninstall(
    const DelAppItem* item,
    const DelAppInfo* info,
    Storage* storage,
    bool with_data);
