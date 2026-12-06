#!/bin/bash
# make_sessions.sh - creates every transaction session input used by weekly.sh.
#
# Each session is ONE line:   session DAY NAME "line|line|line..."
# The text between the quotes is exactly what a person would type into the Front End,
# one typed line per "|". The file written is sessions/dayDAY/NAME.inp.
#
# Run it once, it rebuilds sessions/ from scratch.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
rm -rf "$SCRIPT_DIR/sessions"

session() {   # session DAY NAME "typed|lines"
    mkdir -p "$SCRIPT_DIR/sessions/day$1"
    printf '%s\n' "${3//|/$'\n'}" > "$SCRIPT_DIR/sessions/day$1/$2.inp"
}

# DAY 1
session 1 01_admin_creates_accounts            "login|admin|create|newbuyer|BS|create|newseller|SS|create|newfull|FS|create|manager1|AM|logout"
session 1 02_fulluser_tops_up_and_sells        "login|fulluser|addcredit|200|sell|Celeste|20.00|sell|Hollow Knight|15.50|logout"
session 1 03_selluser_lists_a_game             "login|selluser|sell|Terraria|9.99|logout"
session 1 04_buyuser_buys_stardew              "login|buyuser|buy|Stardew Valley|selluser|logout"
session 1 05_fulluser_buys_stardew             "login|fulluser|buy|Stardew Valley|selluser|logout"
session 1 06_fulluser_buys_stardew_again       "login|fulluser|buy|Stardew Valley|selluser|logout"
session 1 07_richuser_tops_up                  "login|richuser|addcredit|999|logout"
session 1 08_richuser_tops_up_again            "login|richuser|addcredit|999|logout"
session 1 09_admin_refunds_buyuser             "login|admin|refund|buyuser|selluser|10.00|logout"
session 1 10_pooruser_browses                  "login|pooruser|list|search|dew|logout"

# DAY 2
session 2 01_newbuyer_tops_up_and_buys         "login|newbuyer|addcredit|100|buy|Celeste|fulluser|logout"
session 2 02_newseller_lists_a_game            "login|newseller|sell|Balatro|14.99|logout"
session 2 03_fulluser_buys_terraria            "login|fulluser|buy|Terraria|selluser|logout"
session 2 04_manager_adds_credit_and_cannot_sell "login|manager1|addcredit|50|buyuser|sell|Nope|1.00|logout"
session 2 05_admin_deletes_pooruser            "login|admin|delete|pooruser|logout"
session 2 06_newfull_tops_up_and_buys          "login|newfull|addcredit|30|buy|Hollow Knight|fulluser|logout"
session 2 07_buyuser_buys_celeste              "login|buyuser|buy|Celeste|fulluser|logout"
session 2 08_admin_refunds_newbuyer            "login|admin|refund|newbuyer|fulluser|5.00|logout"

# DAY 3
session 3 01_richuser_buys_pricey_game         "login|richuser|buy|Pricey Game|selluser|logout"
session 3 02_admin_deletes_selluser_creates_gamedev "login|admin|delete|selluser|create|gamedev|SS|logout"
session 3 03_newbuyer_buys_balatro             "login|newbuyer|buy|Balatro|newseller|logout"
session 3 04_buyuser_buys_from_deleted_seller  "login|buyuser|buy|Terraria|selluser|logout"
session 3 05_long_names                        "login|abcdefghijklmno|sell|The Quest For Twenty Five|999.99|logout"
session 3 06_manager_adds_credit               "login|manager1|addcredit|25|newfull|logout"

# DAY 4
session 4 01_gamedev_lists_a_game              "login|gamedev|sell|Indie Jam|5.00|logout"
session 4 02_newfull_buys_long_named_game      "login|newfull|addcredit|1000|buy|The Quest For Twenty Five|abcdefghijklmno|logout"
session 4 03_admin_refunds_newbuyer            "login|admin|refund|newbuyer|newseller|3.00|logout"
session 4 04_deleted_user_cannot_log_in        "login|selluser|logout"
session 4 05_admin_browses                     "login|admin|listaccounts|list|logout"
session 4 06_richuser_searches                 "login|richuser|search|Game|logout"

# DAY 5
session 5 01_admin_deletes_newfull             "login|admin|delete|newfull|logout"
session 5 02_richuser_lists_top_price_game     "login|richuser|sell|Platinum Edition|999.99|logout"
session 5 03_admin_creates_tempuser            "login|admin|create|tempuser|BS|logout"
session 5 04_admin_creates_tempuser_again      "login|admin|create|tempuser|FS|logout"
session 5 05_admin_creates_existing_gamedev    "login|admin|create|gamedev|SS|logout"
session 5 06_newbuyer_buys_indie_jam           "login|newbuyer|buy|Indie Jam|gamedev|logout"
session 5 07_manager_tops_up_everyone          "login|manager1|addcredit|100|newseller|addcredit|200|gamedev|logout"