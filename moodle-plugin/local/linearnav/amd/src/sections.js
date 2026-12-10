// This file is part of Moodle - http://moodle.org/
//
// Moodle is free software: you can redistribute it and/or modify
// it under the terms of the GNU General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// Moodle is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.
//
// You should have received a copy of the GNU General Public License
// along with Moodle.  If not, see <http://www.gnu.org/licenses/>.

/**
 * Fills the bar for the section a format shows after swapping it in without a page load.
 *
 * @module     local_linearnav/sections
 * @copyright  2026 TU Delft
 * @license    http://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later
 */

import $ from "jquery";
import Templates from "core/templates";
import {enableStickyFooter, disableStickyFooter} from "core/sticky-footer";

const SHOWN = '#region-main [data-for="section"][data-number]';
const FOOTER = "#sticky-footer[data-local-linearnav]";

export const init = () => {
    const node = document.getElementById("local_linearnav-sections");
    const footer = document.querySelector(FOOTER);
    if (!node || !footer) {
        return;
    }
    const {bars, ...labels} = JSON.parse(node.textContent);
    let current = null;

    const show = async (number) => {
        if (number === current) {
            return;
        }
        current = number;
        if (!bars[number]) {
            disableStickyFooter();
            return;
        }
        const {html, js} = await Templates.renderForPromise("local_linearnav/footer", {...labels, ...bars[number]});
        // a later swap may have finished first
        if (current === number) {
            Templates.replaceNodeContents(footer, html, js);
            enableStickyFooter();
        }
    };

    // multitabs announces swaps through jQuery, so a native listener never sees them
    $("body").on("multitabs_section_shown", (e, format) => show(String(format.section)));
    const shown = document.querySelector(SHOWN);
    if (shown) {
        show(shown.dataset.number);
    }
};
