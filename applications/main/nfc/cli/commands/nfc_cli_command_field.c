#include "nfc_cli_command_field.h"

#include <furi_hal_nfc.h>

static void nfc_cli_field(PipeSide* pipe, FuriString* args, void* context) {
    UNUSED(args);

    // This command bypasses nfc_cli_command_processor, but a previous action
    // (raw -k) may still own a running poller and the NFC GPIO ISR. Release it
    // before touching furi_hal_nfc, see nfc_cli_command_processor_release_action().
    nfc_cli_command_processor_release_action(context);

    furi_hal_nfc_low_power_mode_stop();
    furi_hal_nfc_poller_field_on();

    printf("Pole je zapnute. Nenechavejte zarizeni v tomto rezimu prilis dlouho.\r\n");
    printf("Stiskni Ctrl+C pro preruseni\r\n");

    while(!cli_is_pipe_broken_or_is_etx_next_char(pipe)) {
        furi_delay_ms(50);
    }

    furi_hal_nfc_low_power_mode_start();
}

const NfcCliCommandDescriptor field_cmd = {
    .name = "field",
    .description = "Zapne NFC pole",
    .callback = nfc_cli_field,
    .action_count = 0,
    .actions = NULL,
};
