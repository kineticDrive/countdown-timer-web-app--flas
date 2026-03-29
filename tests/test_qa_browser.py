"""
QA Browser Tests — Countdown Timer Web App
Uses Playwright to test all timer states, transitions, and edge cases.
"""
import re
import pytest
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5099"


@pytest.fixture(scope="module")
def server():
    """Start Flask dev server for testing."""
    import subprocess
    import time

    proc = subprocess.Popen(
        ["python3", "-m", "flask", "run", "--port", "5099"],
        env={
            "FLASK_APP": "app.py",
            "PATH": __import__("os").environ["PATH"],
            "HOME": __import__("os").environ["HOME"],
        },
        cwd=str(__import__("pathlib").Path(__file__).resolve().parent.parent),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    time.sleep(2)  # wait for server to start
    yield proc
    proc.terminate()
    proc.wait()


@pytest.fixture
def timer_page(page: Page, server):
    """Navigate to the timer page and return the page object."""
    page.goto(BASE_URL)
    return page


# ── Page Load ──────────────────────────────────────────────


class TestPageLoad:
    def test_page_loads(self, timer_page: Page):
        expect(timer_page).to_have_title("Countdown Timer")

    def test_initial_display_shows_00_00(self, timer_page: Page):
        display = timer_page.locator("#timer-display")
        expect(display).to_have_text("00:00")

    def test_initial_inputs_are_zero(self, timer_page: Page):
        expect(timer_page.locator("#input-minutes")).to_have_value("0")
        expect(timer_page.locator("#input-seconds")).to_have_value("0")

    def test_start_button_disabled_initially(self, timer_page: Page):
        expect(timer_page.locator("#btn-start")).to_be_disabled()

    def test_pause_button_disabled_initially(self, timer_page: Page):
        expect(timer_page.locator("#btn-pause")).to_be_disabled()

    def test_reset_button_disabled_initially(self, timer_page: Page):
        expect(timer_page.locator("#btn-reset")).to_be_disabled()


# ── Input Behavior ─────────────────────────────────────────


class TestInputBehavior:
    def test_entering_minutes_enables_start(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("1")
        expect(timer_page.locator("#btn-start")).to_be_enabled()

    def test_entering_seconds_enables_start(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("30")
        expect(timer_page.locator("#btn-start")).to_be_enabled()

    def test_entering_zero_keeps_start_disabled(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("0")
        timer_page.locator("#input-seconds").fill("0")
        expect(timer_page.locator("#btn-start")).to_be_disabled()


# ── Start / Running State ──────────────────────────────────


class TestStartRunning:
    def test_start_shows_correct_time(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("1")
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        display = timer_page.locator("#timer-display")
        expect(display).to_have_text("01:30")

    def test_start_disables_inputs(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("1")
        timer_page.locator("#btn-start").click()
        expect(timer_page.locator("#input-minutes")).to_be_disabled()
        expect(timer_page.locator("#input-seconds")).to_be_disabled()

    def test_start_disables_start_button(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("1")
        timer_page.locator("#btn-start").click()
        expect(timer_page.locator("#btn-start")).to_be_disabled()

    def test_start_enables_pause_button(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("1")
        timer_page.locator("#btn-start").click()
        expect(timer_page.locator("#btn-pause")).to_be_enabled()

    def test_start_enables_reset_button(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("1")
        timer_page.locator("#btn-start").click()
        expect(timer_page.locator("#btn-reset")).to_be_enabled()

    def test_timer_decrements(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("5")
        timer_page.locator("#btn-start").click()
        display = timer_page.locator("#timer-display")
        expect(display).to_have_text("00:05")
        # Wait ~1.5s and check it decremented
        timer_page.wait_for_timeout(1500)
        text = display.text_content()
        assert text in ("00:04", "00:03"), f"Expected decrement, got {text}"


# ── Pause State ────────────────────────────────────────────


class TestPause:
    def test_pause_freezes_display(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(1500)
        timer_page.locator("#btn-pause").click()
        frozen = timer_page.locator("#timer-display").text_content()
        timer_page.wait_for_timeout(2000)
        after = timer_page.locator("#timer-display").text_content()
        assert frozen == after, f"Display changed while paused: {frozen} → {after}"

    def test_pause_enables_start_button(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        expect(timer_page.locator("#btn-start")).to_be_enabled()

    def test_pause_disables_pause_button(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        expect(timer_page.locator("#btn-pause")).to_be_disabled()

    def test_pause_keeps_inputs_disabled(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        expect(timer_page.locator("#input-minutes")).to_be_disabled()
        expect(timer_page.locator("#input-seconds")).to_be_disabled()


# ── Resume (Start after Pause) ─────────────────────────────


class TestResume:
    def test_resume_continues_countdown(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(1500)
        timer_page.locator("#btn-pause").click()
        paused_text = timer_page.locator("#timer-display").text_content()
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(1500)
        resumed_text = timer_page.locator("#timer-display").text_content()
        assert resumed_text != paused_text, f"Timer didn't resume: still {paused_text}"


# ── Reset ──────────────────────────────────────────────────


class TestReset:
    def test_reset_during_running(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(500)
        timer_page.locator("#btn-reset").click()
        display = timer_page.locator("#timer-display")
        expect(display).to_have_text("00:00")

    def test_reset_re_enables_inputs(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-reset").click()
        expect(timer_page.locator("#input-minutes")).to_be_enabled()
        expect(timer_page.locator("#input-seconds")).to_be_enabled()

    def test_reset_clears_input_values(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("5")
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-reset").click()
        expect(timer_page.locator("#input-minutes")).to_have_value("0")
        expect(timer_page.locator("#input-seconds")).to_have_value("0")

    def test_reset_from_paused(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        timer_page.locator("#btn-reset").click()
        expect(timer_page.locator("#timer-display")).to_have_text("00:00")
        expect(timer_page.locator("#input-minutes")).to_be_enabled()

    def test_reset_disables_all_buttons(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-reset").click()
        expect(timer_page.locator("#btn-start")).to_be_disabled()
        expect(timer_page.locator("#btn-pause")).to_be_disabled()
        expect(timer_page.locator("#btn-reset")).to_be_disabled()


# ── Timer Completion ───────────────────────────────────────


class TestCompletion:
    def test_timer_stops_at_zero(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("2")
        timer_page.locator("#btn-start").click()
        # Wait for completion (2 ticks + margin)
        timer_page.wait_for_timeout(3500)
        display = timer_page.locator("#timer-display")
        expect(display).to_have_text("00:00")

    def test_timer_does_not_go_negative(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("1")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(3000)
        text = timer_page.locator("#timer-display").text_content()
        assert text == "00:00", f"Timer went past zero: {text}"

    def test_finished_class_added_on_completion(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("1")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(2500)
        display = timer_page.locator("#timer-display")
        expect(display).to_have_class(re.compile(r"finished"))

    def test_buttons_after_completion(self, timer_page: Page):
        """After timer completes, Start enabled (duration=1s still set), Pause disabled, Reset enabled."""
        timer_page.locator("#input-seconds").fill("1")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(2500)
        expect(timer_page.locator("#btn-pause")).to_be_disabled()
        expect(timer_page.locator("#btn-start")).to_be_enabled()
        expect(timer_page.locator("#btn-reset")).to_be_enabled()

    def test_reset_after_completion_removes_finished_class(self, timer_page: Page):
        """Reset after completion should remove the 'finished' CSS class."""
        timer_page.locator("#input-seconds").fill("1")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(2500)
        display = timer_page.locator("#timer-display")
        expect(display).to_have_class(re.compile(r"finished"))
        timer_page.locator("#btn-reset").click()
        expect(display).not_to_have_class(re.compile(r"finished"))

    def test_reuse_timer_after_completion(self, timer_page: Page):
        """Full post-completion re-use: complete → reset → set new duration → start."""
        timer_page.locator("#input-seconds").fill("1")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(2500)
        expect(timer_page.locator("#timer-display")).to_have_text("00:00")
        timer_page.locator("#btn-reset").click()
        timer_page.locator("#input-minutes").fill("2")
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        expect(timer_page.locator("#timer-display")).to_have_text("02:30")
        expect(timer_page.locator("#btn-pause")).to_be_enabled()

    def test_inputs_re_enabled_after_completion(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("1")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(2500)
        expect(timer_page.locator("#input-minutes")).to_be_enabled()
        expect(timer_page.locator("#input-seconds")).to_be_enabled()


# ── Edge Cases ─────────────────────────────────────────────


class TestEdgeCases:
    def test_seconds_clamped_to_59(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("99")
        timer_page.locator("#input-minutes").click()  # trigger blur/input
        timer_page.locator("#btn-start").click()
        display_text = timer_page.locator("#timer-display").text_content()
        # 99 seconds should be clamped to 59 → display 00:59
        assert display_text == "00:59", f"Seconds not clamped: {display_text}"

    def test_minutes_clamped_to_99(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("150")
        timer_page.locator("#input-seconds").click()
        timer_page.locator("#btn-start").click()
        display_text = timer_page.locator("#timer-display").text_content()
        assert display_text == "99:00", f"Minutes not clamped: {display_text}"

    def test_negative_input_clamped_to_zero(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("-5")
        timer_page.locator("#input-seconds").fill("-10")
        timer_page.locator("#input-minutes").click()
        expect(timer_page.locator("#btn-start")).to_be_disabled()

    def test_empty_input_treated_as_zero(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("")
        timer_page.locator("#input-seconds").fill("")
        timer_page.locator("#input-minutes").click()
        expect(timer_page.locator("#btn-start")).to_be_disabled()

    def test_rapid_start_pause_start(self, timer_page: Page):
        """Rapid state transitions shouldn't break the timer."""
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        timer_page.locator("#btn-start").click()
        # Timer should still be running
        expect(timer_page.locator("#btn-pause")).to_be_enabled()
        expect(timer_page.locator("#btn-start")).to_be_disabled()

    def test_max_duration_99_59(self, timer_page: Page):
        timer_page.locator("#input-minutes").fill("99")
        timer_page.locator("#input-seconds").fill("59")
        timer_page.locator("#btn-start").click()
        expect(timer_page.locator("#timer-display")).to_have_text("99:59")


# ── Regression Tests ──────────────────────────────────────


class TestRegressionAccessibility:
    """Regression: ISSUE-001 — timer display missing aria-live and role attributes
    Found by /qa on 2026-03-28
    Report: .gstack/qa-reports/qa-report-countdown-timer-2026-03-28.md
    """

    def test_timer_display_has_aria_live(self, timer_page: Page):
        display = timer_page.locator("#timer-display")
        expect(display).to_have_attribute("aria-live", "polite")

    def test_timer_display_has_role_timer(self, timer_page: Page):
        display = timer_page.locator("#timer-display")
        expect(display).to_have_attribute("role", "timer")


class TestRegressionPausedIndicator:
    """Regression: ISSUE-002 — no visual indicator when timer is paused
    Found by /qa on 2026-03-28
    Report: .gstack/qa-reports/qa-report-countdown-timer-2026-03-28.md
    """

    def test_paused_class_added_on_pause(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        display = timer_page.locator("#timer-display")
        expect(display).to_have_class(re.compile(r"\bpaused\b"))

    def test_paused_class_removed_on_resume(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        timer_page.locator("#btn-start").click()
        display = timer_page.locator("#timer-display")
        expect(display).not_to_have_class(re.compile(r"\bpaused\b"))

    def test_paused_class_removed_on_reset(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        timer_page.locator("#btn-pause").click()
        timer_page.locator("#btn-reset").click()
        display = timer_page.locator("#timer-display")
        expect(display).not_to_have_class(re.compile(r"\bpaused\b"))

    def test_no_paused_class_while_running(self, timer_page: Page):
        timer_page.locator("#input-seconds").fill("30")
        timer_page.locator("#btn-start").click()
        display = timer_page.locator("#timer-display")
        expect(display).not_to_have_class(re.compile(r"\bpaused\b"))


# ── Critical Paths (End-to-End) ───────────────────────────


class TestCriticalPaths:
    """Full end-to-end user journeys that must work."""

    def test_happy_path_to_completion(self, timer_page: Page):
        """CP-1: Set duration → Start → Timer counts to 00:00 → Finished state."""
        display = timer_page.locator("#timer-display")

        # Set 3 seconds
        timer_page.locator("#input-seconds").fill("3")
        expect(timer_page.locator("#btn-start")).to_be_enabled()

        # Start
        timer_page.locator("#btn-start").click()
        expect(display).to_have_text("00:03")
        expect(timer_page.locator("#input-minutes")).to_be_disabled()
        expect(timer_page.locator("#input-seconds")).to_be_disabled()
        expect(timer_page.locator("#btn-start")).to_be_disabled()
        expect(timer_page.locator("#btn-pause")).to_be_enabled()
        expect(timer_page.locator("#btn-reset")).to_be_enabled()

        # Wait for completion (3 ticks + margin)
        timer_page.wait_for_timeout(4500)

        # Verify finished state
        expect(display).to_have_text("00:00")
        expect(display).to_have_class(re.compile(r"finished"))
        expect(timer_page.locator("#btn-pause")).to_be_disabled()
        expect(timer_page.locator("#input-minutes")).to_be_enabled()
        expect(timer_page.locator("#input-seconds")).to_be_enabled()

    def test_pause_resume_to_completion(self, timer_page: Page):
        """CP-2: Set → Start → Pause → Verify frozen → Resume → Completes at 00:00."""
        display = timer_page.locator("#timer-display")

        # Set 4 seconds and start
        timer_page.locator("#input-seconds").fill("4")
        timer_page.locator("#btn-start").click()
        expect(display).to_have_text("00:04")

        # Let 1 tick happen, then pause
        timer_page.wait_for_timeout(1500)
        timer_page.locator("#btn-pause").click()
        paused_time = display.text_content()
        expect(display).to_have_class(re.compile(r"\bpaused\b"))

        # Verify frozen for 2 seconds
        timer_page.wait_for_timeout(2000)
        assert display.text_content() == paused_time, "Timer moved while paused"

        # Resume
        timer_page.locator("#btn-start").click()
        expect(display).not_to_have_class(re.compile(r"\bpaused\b"))
        expect(timer_page.locator("#btn-pause")).to_be_enabled()

        # Wait for remaining time to complete (at most 3 ticks + margin)
        timer_page.wait_for_timeout(5000)

        # Verify completion
        expect(display).to_have_text("00:00")
        expect(display).to_have_class(re.compile(r"finished"))

    def test_reset_midrun_and_restart(self, timer_page: Page):
        """CP-3: Set → Start → Reset mid-countdown → Set new duration → Start new timer."""
        display = timer_page.locator("#timer-display")

        # First timer: set 10 seconds and start
        timer_page.locator("#input-seconds").fill("10")
        timer_page.locator("#btn-start").click()
        expect(display).to_have_text("00:10")

        # Let it run briefly, then reset
        timer_page.wait_for_timeout(1500)
        timer_page.locator("#btn-reset").click()

        # Verify clean reset
        expect(display).to_have_text("00:00")
        expect(timer_page.locator("#input-minutes")).to_be_enabled()
        expect(timer_page.locator("#input-seconds")).to_be_enabled()
        expect(timer_page.locator("#input-minutes")).to_have_value("0")
        expect(timer_page.locator("#input-seconds")).to_have_value("0")
        expect(timer_page.locator("#btn-start")).to_be_disabled()

        # Set a completely different duration and start again
        timer_page.locator("#input-minutes").fill("1")
        timer_page.locator("#input-seconds").fill("15")
        timer_page.locator("#btn-start").click()

        # Verify new timer started correctly
        expect(display).to_have_text("01:15")
        expect(timer_page.locator("#btn-pause")).to_be_enabled()
        expect(timer_page.locator("#btn-start")).to_be_disabled()

    def test_multiple_consecutive_timer_cycles(self, timer_page: Page):
        """CP-4: Complete timer → Reset → New timer → Complete again."""
        display = timer_page.locator("#timer-display")

        # ── Cycle 1: 2 seconds ──
        timer_page.locator("#input-seconds").fill("2")
        timer_page.locator("#btn-start").click()
        timer_page.wait_for_timeout(3500)
        expect(display).to_have_text("00:00")
        expect(display).to_have_class(re.compile(r"finished"))

        # Reset after first completion
        timer_page.locator("#btn-reset").click()
        expect(display).to_have_text("00:00")
        expect(display).not_to_have_class(re.compile(r"finished"))

        # ── Cycle 2: 3 seconds ──
        timer_page.locator("#input-seconds").fill("3")
        timer_page.locator("#btn-start").click()
        expect(display).to_have_text("00:03")
        expect(display).not_to_have_class(re.compile(r"finished"))
        timer_page.wait_for_timeout(4500)

        # Verify second completion
        expect(display).to_have_text("00:00")
        expect(display).to_have_class(re.compile(r"finished"))
        expect(timer_page.locator("#btn-pause")).to_be_disabled()
        expect(timer_page.locator("#input-minutes")).to_be_enabled()
