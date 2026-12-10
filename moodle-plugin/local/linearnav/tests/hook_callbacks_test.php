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
 * Tests for the footer hook.
 *
 * @package    local_linearnav
 * @copyright  2026 TU Delft
 * @license    http://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later
 */

namespace local_linearnav;

use PHPUnit\Framework\Attributes\CoversClass;
use core\hook\output\before_footer_html_generation;
use core\hook\output\before_http_headers;

/**
 * Footer hook tests.
 */
#[CoversClass(hook_callbacks::class)]
final class hook_callbacks_test extends \advanced_testcase {
    /**
     * Run the hook on a fresh page for a cm and an `lnav` value.
     *
     * @param \stdClass $course
     * @param int $cmid
     * @param string $lnav
     * @return string hook output
     */
    private function footer(\stdClass $course, int $cmid, string $lnav): string {
        $hook = new before_footer_html_generation($this->page($course, $cmid, $lnav)->get_renderer('core'));
        hook_callbacks::before_footer($hook);
        return $hook->get_output();
    }

    /**
     * Fresh page for a cm, with `lnav` set in the request.
     *
     * @param \stdClass $course
     * @param int $cmid
     * @param string $lnav
     * @return \moodle_page
     */
    private function page(\stdClass $course, int $cmid, string $lnav): \moodle_page {
        $_GET['lnav'] = $lnav;
        $page = new \moodle_page();
        $page->set_cm(get_fast_modinfo($course)->get_cm($cmid), $course);
        $page->set_url('/mod/page/view.php', ['id' => $cmid]);
        $page->set_pagelayout('incourse');
        return $page;
    }

    public function test_missing_or_stale_key_falls_back_to_the_page(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        $gen = $this->getDataGenerator();
        $course = $gen->create_course();
        $a = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $b = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        [$ka] = plan::for_course($course)->keys();
        $next = 'id=' . $b->cmid . '&amp;lnav=';

        $this->assertStringContainsString($next, $this->footer($course, $a->cmid, ''));
        $this->assertStringNotContainsString('course/view.php', $this->footer($course, $a->cmid, ''));
        $this->assertStringContainsString($next, $this->footer($course, $a->cmid, 'deadbeef0000'));
        $this->assertStringContainsString($next, $this->footer($course, $a->cmid, $ka));
        $this->assertStringNotContainsString($next, $this->footer($course, $b->cmid, $ka));
    }

    public function test_button_labels_come_from_settings(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        $gen = $this->getDataGenerator();
        $course = $gen->create_course();
        $a = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $b = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);

        $this->assertStringContainsString('>Next<', $this->footer($course, $a->cmid, ''));
        $this->assertStringContainsString('data-local-linearnav="1"', $this->footer($course, $a->cmid, ''));
        set_config('nextlabel', '"Verder"', 'local_linearnav');
        set_config('prevlabel', '"< Terug"', 'local_linearnav');
        $this->assertStringContainsString('>Verder<', $this->footer($course, $a->cmid, ''));
        $this->assertStringContainsString('>&lt; Terug<', $this->footer($course, $b->cmid, ''));

        set_config('nextlabel', '""', 'local_linearnav');
        $this->assertStringContainsString(">\u{00A0}<", $this->footer($course, $a->cmid, ''));
    }

    public function test_button_scale_comes_from_settings(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        $gen = $this->getDataGenerator();
        $course = $gen->create_course();
        $a = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $gen->create_module('page', ['course' => $course->id, 'section' => 0]);

        $this->assertStringContainsString('--local-linearnav-scale: 1"', $this->footer($course, $a->cmid, ''));
        set_config('buttonscale', '1.25', 'local_linearnav');
        $this->assertStringContainsString('--local-linearnav-scale: 1.25"', $this->footer($course, $a->cmid, ''));
    }

    public function test_no_fallback_footer_on_activity_sub_pages(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        $gen = $this->getDataGenerator();
        $course = $gen->create_course();
        $a = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $page = $this->page($course, $a->cmid, '');
        $page->set_url('/mod/page/other.php', ['id' => $a->cmid]);

        $hook = new before_footer_html_generation($page->get_renderer('core'));
        hook_callbacks::before_footer($hook);

        $this->assertStringNotContainsString('local-linearnav', $hook->get_output());
    }

    public function test_keyless_visit_lands_on_the_real_page_not_its_stub(): void {
        global $CFG;

        $this->resetAfterTest();
        $this->setAdminUser();
        set_config('skiplinked', 0, 'local_linearnav');
        $gen = $this->getDataGenerator();
        $course = $gen->create_course(['numsections' => 1], ['createsections' => true]);
        // walk: p1 -> link->R1 -> p2 | R1 -> p3
        $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $r1 = $gen->create_module('page', ['course' => $course->id, 'section' => 1]);
        $gen->create_module('url', [
            'course' => $course->id,
            'section' => 0,
            'externalurl' => $CFG->wwwroot . '/mod/page/view.php?id=' . $r1->cmid,
        ]);
        $p2 = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $p3 = $gen->create_module('page', ['course' => $course->id, 'section' => 1]);
        [, $kstub] = plan::for_course($course)->keys();

        // no key: next is p3
        $this->assertStringContainsString('id=' . $p3->cmid . '&amp;lnav=', $this->footer($course, $r1->cmid, ''));
        // stub key: next is p2
        $this->assertStringContainsString('id=' . $p2->cmid . '&amp;lnav=', $this->footer($course, $r1->cmid, $kstub));
    }

    public function test_stub_marked_viewed_when_target_opened(): void {
        global $CFG;

        $this->resetAfterTest();
        $gen = $this->getDataGenerator();
        $course = $gen->create_course(['enablecompletion' => 1]);
        $student = $gen->create_and_enrol($course, 'student');
        $r1 = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $stub = $gen->create_module('url', [
            'course' => $course->id,
            'section' => 0,
            'externalurl' => $CFG->wwwroot . '/mod/page/view.php?id=' . $r1->cmid,
            'completion' => COMPLETION_TRACKING_AUTOMATIC,
            'completionview' => COMPLETION_VIEW_REQUIRED,
        ]);
        set_config('skiplinked', 0, 'local_linearnav');
        $this->setUser($student);
        [, $kstub] = plan::for_course($course)->keys();

        hook_callbacks::before_http_headers(
            new before_http_headers($this->page($course, $r1->cmid, $kstub)->get_renderer('core'))
        );

        $stubcm = get_fast_modinfo($course)->get_cm($stub->cmid);
        $this->assertEquals(COMPLETION_COMPLETE, (new \completion_info($course))->get_data($stubcm)->completionstate);
    }

    public function test_stub_not_marked_viewed_without_its_key(): void {
        global $CFG;

        $this->resetAfterTest();
        $gen = $this->getDataGenerator();
        $course = $gen->create_course(['enablecompletion' => 1]);
        $student = $gen->create_and_enrol($course, 'student');
        $r1 = $gen->create_module('page', ['course' => $course->id, 'section' => 0]);
        $stub = $gen->create_module('url', [
            'course' => $course->id,
            'section' => 0,
            'externalurl' => $CFG->wwwroot . '/mod/page/view.php?id=' . $r1->cmid,
            'completion' => COMPLETION_TRACKING_AUTOMATIC,
            'completionview' => COMPLETION_VIEW_REQUIRED,
        ]);
        set_config('skiplinked', 0, 'local_linearnav');
        $this->setUser($student);

        hook_callbacks::before_http_headers(
            new before_http_headers($this->page($course, $r1->cmid, '')->get_renderer('core'))
        );

        $stubcm = get_fast_modinfo($course)->get_cm($stub->cmid);
        $this->assertEquals(COMPLETION_INCOMPLETE, (new \completion_info($course))->get_data($stubcm)->completionstate);
    }

    public function test_footer_on_section_page(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        set_config('includetopsections', 1, 'local_linearnav');
        $gen = $this->getDataGenerator();
        $course = $gen->create_course(['numsections' => 1], ['createsections' => true]);
        $a = $gen->create_module('page', ['course' => $course->id, 'section' => 1]);
        $plan = plan::for_course($course);
        $key = $plan->keys()[1];
        $sectionid = $plan->get($key)['targetid'];

        $_GET['lnav'] = $key;
        $page = new \moodle_page();
        $page->set_course($course);
        $page->set_url('/course/section.php', ['id' => $sectionid]);
        $page->set_pagelayout('course');
        $hook = new before_footer_html_generation($page->get_renderer('core'));
        hook_callbacks::before_footer($hook);

        $this->assertStringContainsString('id=' . $a->cmid . '&amp;lnav=', $hook->get_output());
    }

    /**
     * Run the hook on a multitabs course page.
     *
     * @param \stdClass $course
     * @return string hook output
     */
    private function course_page(\stdClass $course): string {
        $_GET['lnav'] = '';
        $page = new \moodle_page();
        $page->set_course($course);
        // the faked format isn't installed, core warns once and falls back to topics
        $this->resetDebugging();
        $page->set_url('/course/view.php', ['id' => $course->id]);
        $page->set_pagelayout('course');
        $page->set_pagetype('course-view-' . $course->format);
        $hook = new before_footer_html_generation($page->get_renderer('core'));
        hook_callbacks::before_footer($hook);
        return $hook->get_output();
    }

    /**
     * Two sections with a page each, format field set without installing the format.
     *
     * @param string $format
     * @return \stdClass
     */
    private function two_sections(string $format): \stdClass {
        global $DB;

        $gen = $this->getDataGenerator();
        $course = $gen->create_course(['numsections' => 2], ['createsections' => true]);
        $gen->create_module('page', ['course' => $course->id, 'section' => 1, 'name' => 'P1']);
        $gen->create_module('page', ['course' => $course->id, 'section' => 2, 'name' => 'P2']);
        $DB->set_field('course', 'format', $format, ['id' => $course->id]);
        rebuild_course_cache($course->id, true);
        return get_course($course->id);
    }

    public function test_multitabs_course_page_ships_section_bars_and_an_empty_footer(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        set_config('includetopsections', 1, 'local_linearnav');
        $course = $this->two_sections(plan::MULTITABS);

        $html = $this->course_page($course);

        $this->assertMatchesRegularExpression('/<script[^>]*id="local_linearnav-sections"/', $html);
        preg_match('/id="local_linearnav-sections">(.*?)<\/script>/s', $html, $m);
        $data = json_decode($m[1], true);
        $this->assertSame(['0', '1', '2'], array_map('strval', array_keys($data['bars'])));
        $this->assertSame('P1', $data['bars'][2]['prev']['name']);
        $this->assertSame('P2', $data['bars'][2]['next']['name']);
        $this->assertArrayHasKey('prevlabel', $data);
        $this->assertStringContainsString('data-local-linearnav="1"', $html);
        $this->assertStringContainsString('data-disable="true"', $html);
        $this->assertStringNotContainsString('btn-primary', $html);
    }

    public function test_multitabs_course_page_without_section_stops_has_no_footer(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        set_config('includetopsections', 0, 'local_linearnav');
        $course = $this->two_sections(plan::MULTITABS);

        $html = $this->course_page($course);

        $this->assertStringNotContainsString('local_linearnav-sections', $html);
        $this->assertStringNotContainsString('sticky-footer', $html);
    }

    public function test_core_course_page_has_no_section_bars(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        set_config('includetopsections', 1, 'local_linearnav');
        $course = $this->two_sections('topics');

        $html = $this->course_page($course);

        $this->assertStringNotContainsString('local_linearnav-sections', $html);
        $this->assertStringNotContainsString('sticky-footer', $html);
    }
}
