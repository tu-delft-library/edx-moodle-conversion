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
 * Hook callbacks.
 *
 * @package    local_linearnav
 * @copyright  2026 TU Delft
 * @license    http://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later
 */

namespace local_linearnav;

use core\hook\output\before_footer_html_generation;
use core\hook\output\before_http_headers;
use core\output\sticky_footer;
use html_writer;

/**
 * Renders the plan footer and ships the link map to the page.
 */
final class hook_callbacks {
    /** @var \WeakMap<\moodle_page, plan> plan per page, so both hooks of one request share it */
    private static ?\WeakMap $plans = null;

    /**
     * Replace core linear navigation with the plan footer on course pages.
     *
     * @param before_footer_html_generation $hook
     */
    public static function before_footer(before_footer_html_generation $hook): void {
        $page = $hook->renderer->get_page();
        if ($page->course->id == SITEID || !in_array($page->pagelayout, ['course', 'incourse'], true)) {
            return;
        }

        // Core's navigation footer only exists from 5.3.
        $corefooter = method_exists($page, 'set_show_navigation_footer');
        if ($corefooter) {
            $page->set_show_navigation_footer(false);
        }
        $plan = self::plan($page);

        $hook->add_html(html_writer::tag(
            'script',
            json_encode($plan->link_map(), JSON_HEX_TAG | JSON_HEX_AMP),
            ['type' => 'application/json', 'id' => 'local_linearnav-links']
        ));
        $page->requires->js_call_amd('local_linearnav/links', 'init');

        if ($page->pagetype === 'course-view-' . plan::MULTITABS) {
            self::section_bars($hook, $plan, $corefooter);
            return;
        }

        // get stop from key
        $entry = $plan->get(optional_param('lnav', '', PARAM_ALPHANUM));
        // fall back if key missing or stale
        if ($entry === null || !self::is_current($page, $entry)) {
            $entry = self::fallback($plan, $page);
        }
        if ($entry === null || ($corefooter && $page->has_sticky_footer())) {
            return;
        }

        [$prev, $next] = $plan->neighbours($entry['key']);
        $content = $hook->renderer->render_from_template('local_linearnav/footer', [
            'prev' => plan::button($prev),
            'next' => plan::button($next),
        ] + self::labels());
        $hook->add_html($hook->renderer->render(new sticky_footer($content, 'local-linearnav', ['data-local-linearnav' => 1])));
    }

    /**
     * Empty bar plus every section's buttons, filled in by JS for the section multitabs shows.
     *
     * multitabs swaps sections in place, so the bar can't come from the request.
     *
     * @param before_footer_html_generation $hook
     * @param plan $plan
     * @param bool $corefooter
     */
    private static function section_bars(before_footer_html_generation $hook, plan $plan, bool $corefooter): void {
        $bars = $plan->section_bars();
        if (!$bars || ($corefooter && $hook->renderer->get_page()->has_sticky_footer())) {
            return;
        }
        $hook->add_html(html_writer::tag(
            'script',
            json_encode(['bars' => $bars] + self::labels(), JSON_HEX_TAG | JSON_HEX_AMP | JSON_FORCE_OBJECT),
            ['type' => 'application/json', 'id' => 'local_linearnav-sections']
        ));
        $footer = new sticky_footer('', 'local-linearnav', ['data-local-linearnav' => 1]);
        $footer->set_auto_enable(false);
        $hook->add_html($hook->renderer->render($footer));
        $hook->renderer->get_page()->requires->js_call_amd('local_linearnav/sections', 'init');
    }

    /**
     * Button labels and scale for the footer template.
     *
     * @return array{prevlabel: string, nextlabel: string, scale: float}
     */
    private static function labels(): array {
        return [
            'prevlabel' => self::label('prevlabel'),
            'nextlabel' => self::label('nextlabel'),
            'scale' => (float) (get_config('local_linearnav', 'buttonscale') ?: 1),
        ];
    }

    /**
     * Mark a stub viewed when its target page is opened through it, its own view.php is skipped.
     *
     * Runs before headers because completion must be set before any output.
     *
     * @param before_http_headers $hook
     */
    public static function before_http_headers(before_http_headers $hook): void {
        $page = $hook->renderer->get_page();
        $key = optional_param('lnav', '', PARAM_ALPHANUM);
        if ($key === '' || $page->cm === null) {
            return;
        }
        $entry = self::plan($page)->get($key);
        $isstub = $entry !== null && $entry['kind'] === 'cm' && $entry['id'] != $entry['targetid'];
        if (!$isstub || !self::is_current($page, $entry)) {
            return;
        }
        $stub = get_fast_modinfo($page->course)->get_cm($entry['id']);
        (new \completion_info($page->course))->set_module_viewed($stub);
    }

    /**
     * Plan for the page's course, built once per page.
     *
     * @param \moodle_page $page
     * @return plan
     */
    private static function plan(\moodle_page $page): plan {
        self::$plans ??= new \WeakMap();
        return self::$plans[$page] ??= plan::for_course($page->course);
    }

    /**
     * Button text from a quoted setting, empty kept one character wide.
     *
     * @param string $name
     * @return string
     */
    private static function label(string $name): string {
        $text = substr((string) get_config('local_linearnav', $name), 1, -1);
        return $text === '' ? "\u{00A0}" : $text;
    }

    /**
     * Plan entry for a page opened without a usable key.
     *
     * @param plan $plan
     * @param \moodle_page $page
     * @return array|null
     */
    private static function fallback(plan $plan, \moodle_page $page): ?array {
        $first = null;
        foreach ($plan->keys() as $key) {
            $entry = $plan->get($key);
            // skip activity sub-pages
            if (!self::is_current($page, $entry) || !$page->url->compare($entry['url'], URL_MATCH_BASE)) {
                continue;
            }
            // prefer the real page
            if ($entry['id'] == $entry['targetid']) {
                return $entry;
            }
            // else first stub
            $first ??= $entry;
        }
        // null if not in walk
        return $first;
    }

    /**
     * Whether the page being rendered is the one the entry opens.
     *
     * @param \moodle_page $page
     * @param array $entry
     * @return bool
     */
    private static function is_current(\moodle_page $page, array $entry): bool {
        if ($entry['kind'] === 'section') {
            return str_ends_with($page->url->get_path(), '/course/section.php')
                && $page->url->param('id') == $entry['targetid'];
        }
        return $page->cm !== null && $page->cm->id == $entry['targetid'];
    }
}
