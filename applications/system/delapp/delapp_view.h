#pragma once

#include <gui/canvas.h>
#include "delapp_storage.h"

#define DELAPP_ROWS 4

typedef enum {
    DelAppScreenBusy,
    DelAppScreenList,
    DelAppScreenDetail,
    DelAppScreenAskData,
    DelAppScreenMessage,
} DelAppScreen;

typedef struct {
    DelAppScreen screen;
    const char* title; /**< Busy and Message */
    const char* text; /**< Message, may have several lines */
    size_t found; /**< Busy: number of apps found, 0 for none to show */
    DelAppList list;
    size_t selected;
    size_t top; /**< First visible row */
    size_t scroll; /**< Animation step of texts too long to fit */
    DelAppInfo info;
} DelAppModel;

void delapp_view_draw(Canvas* canvas, void* model);
