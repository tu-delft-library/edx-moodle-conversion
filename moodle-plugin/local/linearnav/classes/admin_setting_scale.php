<?php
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
 * Slider for the button scale.
 *
 * @package    local_linearnav
 * @copyright  2026 TU Delft
 * @license    http://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later
 */

namespace local_linearnav;

/**
 * Range input stored as a factor, 1 is the theme's own button size.
 */
class admin_setting_scale extends \admin_setting_configtext {
    /** @var float smallest factor */
    public const MIN = 0.25;
    /** @var float largest factor */
    public const MAX = 1.5;

    #[\Override]
    public function validate($data) {
        return is_numeric($data) && $data >= self::MIN && $data <= self::MAX
            ? true : get_string('buttonscale_invalid', 'local_linearnav', ['min' => self::MIN, 'max' => self::MAX]);
    }

    #[\Override]
    public function output_html($data, $query = '') {
        global $PAGE;

        $id = $this->get_id();
        $value = is_numeric($data) ? (float) $data : 1.0;
        $element = \html_writer::empty_tag('input', [
            'type' => 'range',
            'id' => $id,
            'name' => $this->get_full_name(),
            'value' => $value,
            'min' => self::MIN,
            'max' => self::MAX,
            'step' => 0.05,
            'class' => 'form-range w-50 align-middle',
        ]) . \html_writer::tag('output', round($value * 100) . '%', ['id' => $id . '_value', 'class' => 'ms-2']);
        $PAGE->requires->js_call_amd('local_linearnav/scale', 'init', [$id]);
        return format_admin_setting($this, $this->visiblename, $element, $this->description, true, '', null, $query);
    }
}
