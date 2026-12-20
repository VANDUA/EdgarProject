# This file will help Edgar understand messages and decide how to respond

from .dependencies import *
from .settings import * 
from .response_data import *

class ResponseMixin:
    # Window and document command responses
    def _respond_to_window_command(
        self, text
    ) -> Optional[tuple[str, str]]:
        command = self._normalize_text(text)
        command = re.sub(
            r"^(?:(?:please|edgar|can you|could you)\s+)+", "", command
        )
        if command in {
            "open document",
            "open a document",
            "open new document",
            "open a new document",
            "create new document",
            "create a new document",
            "new document",
        }:
            return self._open_document()
        if command in {
            "save",
            "save document",
            "save the document",
            "save open document",
            "save the open document",
            "save current document",
            "save the current document",
        }:
            return self._save_current_document()
        if command in {
            "close file",
            "close the file",
            "close this file",
            "close current file",
            "close the current file",
            "close document",
            "close the document",
            "close this document",
            "close current document",
            "close the current document",
        }:
            return self._close_current_document()
        if command in {
            "close window",
            "close the window",
            "close current window",
            "close the current window",
        }:
            return self._close_current_window()
        if command in {
            "close application",
            "close the application",
            "close current application",
            "close the current application",
            "quit application",
            "quit the application",
        }:
            return self._close_current_application()
        return None
    
    # Assistant command responses: help, files, time, and date
    def _respond(self, text) -> tuple[str, str]:
        normalized = self._normalize_text(text)
        if normalized in HELP_COMMANDS:
            return (HELP_RESPONSE, "wave")
    
        window_response = self._respond_to_window_command(text)
        if window_response is not None:
            return window_response
    
        file_response = self._respond_to_files(text)
        if file_response is not None:
            return file_response
    
        if TIME_PATTERN.search(normalized):
            return (
                f"It's {datetime.now().strftime('%I:%M %p').lstrip('0')}. "
                "Try to spend it wisely; I have no such plans.",
                "curious",
            )
    
        if DATE_PATTERN.search(normalized):
            return (
                f"Today is {datetime.now().strftime('%A, %B %d, %Y')}. "
                "Another chance to pretend we're organized.",
                "curious",
            )
    
        timer_match = TIMER_PATTERN.search(normalized)
        if timer_match:
            return self._respond_to_timer(timer_match)
    
        checklist_response = self._respond_to_checklist(text, normalized)
        if checklist_response is not None:
            return checklist_response
    
        notes_response = self._respond_to_notes(text, normalized)
        if notes_response is not None:
            return notes_response
    
        animation_response = self._respond_to_animation(normalized)
        if animation_response is not None:
            return animation_response
    
        local_response = self._respond_from_library(normalized)
        if local_response is not None:
            return local_response
    
        return (
            "I don't know that one. Shocking, I know. Try “help” to see what "
            "I can do, or ask me another way.",
            "think",
        )
    
    @staticmethod
    def _normalize_text(text):
        normalized = re.sub(r"[^\w\s]", "", text.lower())
        return " ".join(normalized.split())
    
    def _respond_to_timer(self, timer_match):
        amount = int(timer_match.group(1))
        unit = timer_match.group(2)
        seconds = amount * (60 if unit.startswith("minute") else 1)
        if seconds < 1:
            return (
                "Pick a timer longer than zero seconds. Even I can't work with "
                "nothing.",
                "confused",
            )
        if seconds > 86400:
            return (
                "Timers top out at 24 hours. Even I have limits, inconvenient "
                "though that is.",
                "confused",
            )
    
        deadline = time.monotonic() + seconds
    
        def finish_timer():
            message = (
                f"Your {amount} {unit} timer is up. "
                "Consider this your scheduled interruption."
            )
            self._set_bubble(message)
            self._add_message(message, is_user=False)
            self._cancel_behavior()
            self._stop_travel()
            self._play_animation(
                "excited",
                on_complete=lambda: self._run_timer_celebration(3),
            )
    
        self._schedule_tracked_job(
            self.timer_jobs, seconds * 1000, finish_timer
        )
        for elapsed in range(300, seconds, 300):
            if seconds - elapsed < 300:
                break
    
            def timer_update():
                remaining = max(0, deadline - time.monotonic())
                minutes_left = max(1, int((remaining + 59) // 60))
                message = (
                    f"{minutes_left} minute"
                    f"{'s' if minutes_left != 1 else ''} left on your timer."
                )
                self._set_bubble(message)
                self._add_message(message, is_user=False)
    
            self._schedule_tracked_job(
                self.timer_jobs, elapsed * 1000, timer_update
            )
        return (
            f"All right, your timer is set for {amount} {unit}. I'll keep an "
            "eye on it.",
            "excited",
        )
    
    def _schedule_tracked_job(self, jobs, delay_ms, callback):
        job_id = None
    
        def run_callback():
            jobs.discard(job_id)
            callback()
    
        job_id = self.root.after(delay_ms, run_callback)
        jobs.add(job_id)
    
    def _run_timer_celebration(self, runs_remaining):
        if runs_remaining <= 0:
            self._finish_behavior()
            return
        max_x = max(0, self.root.winfo_screenwidth() - self.root.winfo_width())
        max_y = max(0, self.root.winfo_screenheight() - self.root.winfo_height())
        target_x = max_x if self.root.winfo_x() <= max_x / 2 else 0
        target_y = max_y if self.root.winfo_y() <= max_y / 2 else 0
        self._start_travel(
            "run",
            on_complete=lambda: self._run_timer_celebration(
                runs_remaining - 1
            ),
            target=(target_x, target_y),
        )
    
    # Notes responses
    def _respond_to_notes(self, text, normalized):
        if normalized in LIST_NOTES_COMMANDS:
            try:
                notes = self._read_notes()
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't read your notes: {error}", "confused")
            if not notes:
                return (
                    "You don't have any saved notes yet. Either you're organized "
                    "or very good at hiding them.",
                    "curious",
                )
            return (
                "Here are your notes. I promise to keep my opinions to myself:\n"
                + "\n".join(f"- {note}" for note in notes),
                "curious",
            )
    
        note_match = NOTE_PATTERN.match(text.strip())
        if note_match is not None:
            note = note_match.group(1).strip()
            try:
                notes = self._read_notes()
                notes.append(note)
                self._save_notes(notes)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't save that note: {error}", "confused")
            return (
                "All right, I've saved that note. Someone has to remember.",
                "happy",
            )
    
        remove_match = NOTE_REMOVE_PATTERN.match(text.strip())
        if remove_match is None:
            return None
        note_to_remove = next(
            value for value in remove_match.groupdict().values()
            if value is not None
        ).strip().strip('"\'')
        try:
            notes = self._read_notes()
            note_index = next(
                (
                    index
                    for index, note in enumerate(notes)
                    if note.casefold() == note_to_remove.casefold()
                ),
                None,
            )
            if note_index is None:
                return (
                    f"I couldn't find “{note_to_remove}” in your notes. "
                    "It may be hiding elsewhere.",
                    "confused",
                )
            removed_note = notes.pop(note_index)
            self._save_notes(notes)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            return (f"I couldn't update your notes: {error}", "confused")
        return (
            f"I removed this from your notes: {removed_note}. One less thing "
            "for both of us.",
            "happy",
        )
    
    # Checklist responses
    def _respond_to_checklist(self, text, normalized):
        if normalized in LIST_CHECKLIST_COMMANDS:
            try:
                items = self._read_checklist()
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't read your checklist: {error}", "confused")
            if not items:
                return (
                    "Your checklist is empty. A rare and suspicious moment of peace.",
                    "curious",
                )
            return (
                "Here's your checklist. I won't keep score. Much:\n"
                + "\n".join(f"- [ ] {item}" for item in items),
                "curious",
            )
    
        add_match = CHECKLIST_ADD_PATTERN.match(text.strip())
        if add_match is not None:
            item = next(
                value for value in add_match.groupdict().values()
                if value is not None
            ).strip().strip('"\'')
            try:
                items = self._read_checklist()
                items.append(item)
                self._save_checklist(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't update your checklist: {error}", "confused")
            return (
                f"I added “{item}” to your checklist. One thing at a time, I suppose.",
                "happy",
            )
    
        edit_match = CHECKLIST_EDIT_PATTERN.match(text.strip())
        if edit_match is not None:
            groups = edit_match.groupdict()
            old_item = (groups.get("leading") or groups.get("old") or "").strip()
            new_item = (groups.get("replacement") or groups.get("new") or "").strip()
            if not old_item or not new_item:
                return None
            try:
                items = self._read_checklist()
                item_index = next(
                    (
                        index
                        for index, item in enumerate(items)
                        if item.casefold() == old_item.casefold()
                    ),
                    None,
                )
                if item_index is None:
                    return (
                        f"I couldn't find “{old_item}” on your checklist.",
                        "confused",
                    )
                cleaned_new_item = new_item.strip('"\'')
                items[item_index] = cleaned_new_item
                self._save_checklist(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't update your checklist: {error}", "confused")
            return (
                f"Updated “{old_item}” to “{cleaned_new_item}” on your checklist.",
                "happy",
            )

        done_match = CHECKLIST_DONE_PATTERN.match(text.strip())
        if done_match is not None:
            completed_item = done_match.group(1).strip()
            try:
                items = self._read_checklist()
                item_index = next(
                    (
                        index
                        for index, item in enumerate(items)
                        if item.casefold() == completed_item.casefold()
                    ),
                    None,
                )
                if item_index is None:
                    return (
                        f"I couldn't find “{completed_item}” on your checklist. "
                        "It may have escaped.",
                        "confused",
                    )
                item = items.pop(item_index)
                self._save_checklist(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't update your checklist: {error}", "confused")
            return (
                f"Checked off “{item}”. Progress, whether we like it or not.",
                "happy",
            )
    
        remove_match = CHECKLIST_REMOVE_PATTERN.match(text.strip())
        if remove_match is not None:
            item_to_remove = next(
                value for value in remove_match.groupdict().values()
                if value is not None
            ).strip().strip('"\'')
            try:
                items = self._read_checklist()
                item_index = next(
                    (
                        index
                        for index, item in enumerate(items)
                        if item.casefold() == item_to_remove.casefold()
                    ),
                    None,
                )
                if item_index is None:
                    return (
                        f"I couldn't find “{item_to_remove}” on your checklist. "
                        "It may have escaped.",
                        "confused",
                    )
                item = items.pop(item_index)
                self._save_checklist(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't update your checklist: {error}", "confused")
            return (
                f"I removed “{item}” from your checklist. It won't be missed.",
                "happy",
            )
    
        return None
    
    # Animation and offline small-talk responses
    def _respond_to_animation(self, normalized):
        command_text = self._normalize_text(normalized)
        for phrase, animation in sorted(
            ANIMATION_COMMANDS.items(), key=lambda item: len(item[0]), reverse=True
        ):
            if any(
                command_text == prefix + phrase
                for prefix in ANIMATION_COMMAND_PREFIXES
            ):
                if animation in {"walk", "run", "fly"}:
                    return (
                        f"All right, I'll {animation} to a random spot. "
                        "A little unpredictability never hurt.",
                        animation,
                    )
                return (
                    f"All right, here's my {animation.replace('_', ' ')} "
                    "animation. Try to contain your excitement.",
                    animation,
                )
        return None
    
    @staticmethod
    def _respond_from_library(normalized):
        for category in LOCAL_RESPONSES.values():
            if any(
                re.search(rf"\b{re.escape(trigger)}\b", normalized)
                for trigger in category.triggers
            ):
                return random.choice(category.replies), category.mood
        return None