# This file will hold Edgar's conversational data

from .dependencies import *
from .settings import *
from .response_data import *

class ConversationMixin:
     # Chat window and conversation display
        def open_chat(self, preserve_reaction=False):
            if not preserve_reaction:
                self._greet()
            if self.chat_window is not None and self.chat_window.winfo_exists():
                self.chat_window.deiconify()
                self.chat_window.lift()
                if self.message_entry is not None:
                    self.message_entry.focus_set()
                return
    
            chat_window = tk.Toplevel(self.root)
            self.chat_window = chat_window
            chat_window.title("Edgar's Assistant")
            chat_window.geometry("500x430")
            chat_window.minsize(360, 320)
            chat_window.configure(bg=COLORS["background"])
            chat_window.grid_columnconfigure(0, weight=1)
            chat_window.grid_rowconfigure(2, weight=1)
            chat_window.attributes("-topmost", self.always_on_top.get())
            chat_window.protocol("WM_DELETE_WINDOW", self._hide_chat)
    
            header = self._build_chat_header(chat_window)
            quick_actions = self._build_quick_actions(chat_window)
            conversation = self._build_conversation(chat_window)
            input_area = self._build_chat_input(chat_window)
            header.grid(row=0, column=0, sticky="ew")
            quick_actions.grid(row=1, column=0, sticky="ew")
            conversation.grid(
                row=2, column=0, sticky="nsew", padx=10, pady=(0, 8)
            )
            input_area.grid(row=3, column=0, sticky="ew")
            chat_window.update_idletasks()
            fixed_height = sum(
                widget.winfo_reqheight()
                for widget in (header, quick_actions, input_area)
            ) + 16
            chat_window.minsize(360, max(320, fixed_height))
    
            chat_window.lift()
            if self.message_entry is not None:
                self.message_entry.focus_set()
    
        def _build_chat_header(self, parent):
            header = tk.Frame(parent, bg=COLORS["panel"], padx=14, pady=10)
            title_block = tk.Frame(header, bg=COLORS["panel"])
            title_block.pack(side="left", fill="x", expand=True)
            tk.Label(
                title_block,
                text="EDGAR",
                bg=COLORS["panel"],
                fg=COLORS["accent"],
                font=("Courier", 11, "bold"),
            ).pack(anchor="w")
            tk.Label(
                title_block,
                text="LOCAL ASSISTANT  ·  READY",
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=("Courier", 8),
            ).pack(anchor="w", pady=(2, 0))
            tk.Button(
                header,
                text="Hide",
                command=self._hide_chat,
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                activebackground=COLORS["panel_light"],
                activeforeground=COLORS["text"],
                bd=0,
                font=("Courier", 12),
                cursor="hand2",
            ).pack(side="right")
            return header
    
        def _build_quick_actions(self, parent):
            quick_actions = tk.Frame(parent, bg=COLORS["background"], padx=12, pady=6)
            tools_menu = tk.Menu(
                quick_actions,
                tearoff=False,
                bg=COLORS["panel"],
                fg=COLORS["text"],
                activebackground=COLORS["panel_light"],
                activeforeground=COLORS["accent"],
                bd=0,
                font=("Courier", 9),
            )
            self.tools_menu = tools_menu
            tools_menu.add_command(
                label="Search files...",
                command=self._prompt_search,
            )
            tools_menu.add_command(
                label="Search the web...",
                command=self._prompt_web_search,
            )
            tools_menu.add_command(
                label="Open browser",
                command=lambda: self._submit_text("open browser"),
            )
            tools_menu.add_separator()
            submenu_options = {
                "tearoff": False,
                "bg": COLORS["panel"],
                "fg": COLORS["text"],
                "activebackground": COLORS["panel_light"],
                "activeforeground": COLORS["accent"],
                "bd": 0,
                "font": ("Courier", 9),
            }
            clock_menu = tk.Menu(tools_menu, **submenu_options)
            clock_menu.add_command(
                label="Show time",
                command=lambda: self._submit_text("time"),
            )
            clock_menu.add_command(
                label="Show date",
                command=lambda: self._submit_text("date"),
            )
            clock_menu.add_command(label="Set timer...", command=self._prompt_timer)
            tools_menu.add_cascade(label="Clock", menu=clock_menu)
            tools_menu.add_command(
                label="Set reminder...", command=self._prompt_reminder
            )
    
            notes_menu = tk.Menu(tools_menu, **submenu_options)
            notes_menu.add_command(
                label="Add note...", command=self._prompt_add_note
            )
            notes_menu.add_command(
                label="Edit note...", command=self._prompt_edit_note
            )
            notes_menu.add_command(
                label="Show notes",
                command=lambda: self._submit_text("show notes"),
            )
            tools_menu.add_cascade(label="Notes", menu=notes_menu)
    
            checklist_menu = tk.Menu(tools_menu, **submenu_options)
            checklist_menu.add_command(
                label="Open checklist...",
                command=self._open_checklist_screen,
            )
            tools_menu.add_cascade(label="Checklist", menu=checklist_menu)
            tools_menu.add_separator()
            self.file_menu = self._build_file_menu(tools_menu)
            tools_menu.add_cascade(label="Files and windows", menu=self.file_menu)
            tools_menu.add_separator()
            tools_menu.add_command(
                label="Help and commands",
                command=lambda: self._submit_text("help"),
            )
            tools_button = tk.Button(
                quick_actions,
                text="Tools  ▾",
                command=lambda: self._show_tools_menu(tools_button),
                bg=COLORS["panel_light"],
                fg=COLORS["accent"],
                activebackground=COLORS["user_bubble"],
                activeforeground=COLORS["text"],
                bd=0,
                padx=12,
                pady=6,
                font=("Courier", 9, "bold"),
                cursor="hand2",
            )
            tools_button.pack(side="left")
            return quick_actions
    
        def _show_tools_menu(self, button):
            self.tools_menu.tk_popup(
                button.winfo_rootx(),
                button.winfo_rooty() + button.winfo_height(),
            )
    
        def _prompt_search(self):
            query = simpledialog.askstring(
                "Search your computer",
                "What file or application are you looking for?",
                parent=self.chat_window or self.root,
            )
            if query and query.strip():
                self._submit_text(f"search {query.strip()}")
    
        def _prompt_web_search(self):
            query = simpledialog.askstring(
                "Search the web",
                "What would you like to search for?",
                parent=self.chat_window or self.root,
            )
            if query and query.strip():
                self._submit_text(f"search the web for {query.strip()}")
    
        def _prompt_timer(self):
            minutes = simpledialog.askinteger(
                "Set timer",
                "How many minutes should I count down?",
                minvalue=1,
                maxvalue=1440,
                parent=self.chat_window or self.root,
            )
            if minutes is not None:
                self._submit_text(f"set a timer for {minutes} minutes")
    
        def _prompt_reminder(self):
            reminder = simpledialog.askstring(
                "Set reminder",
                "What should I remind you about?",
                parent=self.chat_window or self.root,
            )
            if not reminder or not reminder.strip():
                return
            reminder_time = simpledialog.askstring(
                "Set reminder",
                "When? Enter local date and time as YYYY-MM-DD HH:MM.",
                parent=self.chat_window or self.root,
            )
            if not reminder_time:
                return
            try:
                due_at = datetime.strptime(reminder_time.strip(), "%Y-%m-%d %H:%M")
            except ValueError:
                messagebox.showerror(
                    "Invalid reminder time",
                    "Enter a date and time in YYYY-MM-DD HH:MM format.",
                    parent=self.root,
                )
                return
    
            delay_seconds = (due_at - datetime.now()).total_seconds()
            if delay_seconds <= 0:
                messagebox.showerror(
                    "Invalid reminder time",
                    "Choose a reminder time in the future.",
                    parent=self.root,
                )
                return
    
            message = reminder.strip()
    
            def notify():
                self.reminder_jobs.discard(job_id)
                notification = f"Reminder: {message}"
                self._set_bubble(notification)
                self._add_message(notification, is_user=False)
                self._react("excited")
                messagebox.showinfo(
                    "Edgar reminder", message, parent=self.root
                )
    
            job_id = self.root.after(int(delay_seconds * 1000), notify)
            self.reminder_jobs.add(job_id)
            self._show_menu_response(
                f"I'll remind you about “{message}” at "
                f"{due_at.strftime('%Y-%m-%d %H:%M')}.",
                "happy",
            )
    
        def _prompt_add_note(self):
            note = simpledialog.askstring(
                "Add note",
                "What should I remember?",
                parent=self.chat_window or self.root,
            )
            if note and note.strip():
                self._submit_text(f"remember {note.strip()}")
    
        def _prompt_add_checklist_item(self):
            item = simpledialog.askstring(
                "Add checklist item",
                "What should I add to your checklist?",
                parent=self.chat_window or self.root,
            )
            if item and item.strip():
                self._submit_text(f"add {item.strip()} to checklist")
    
        def _prompt_edit_note(self):
            self._prompt_edit_saved_item(
                "Edit note", "note", self._read_notes, self._save_notes
            )
    
        def _prompt_edit_checklist_item(self):
            self._prompt_edit_saved_item(
                "Edit checklist item",
                "checklist item",
                self._read_checklist,
                self._save_checklist,
            )

        def _prompt_complete_checklist_item(self):
            try:
                items = self._read_checklist()
            except (OSError, json.JSONDecodeError, ValueError) as error:
                self._show_menu_response(
                    f"I couldn't read your checklist: {error}", "confused"
                )
                return
            if not items:
                self._show_menu_response(
                    "There are no checklist items to complete.", "curious"
                )
                return

            choices = "\n".join(
                f"{index + 1}. {item}" for index, item in enumerate(items)
            )
            selected = simpledialog.askinteger(
                "Complete checklist item",
                f"Choose the number to complete:\n{choices}",
                minvalue=1,
                maxvalue=len(items),
                parent=self.chat_window or self.root,
            )
            if selected is None:
                return
            completed = items.pop(selected - 1)
            try:
                self._save_checklist(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                self._show_menu_response(
                    f"I couldn't complete that checklist item: {error}", "confused"
                )
                return
            self._show_menu_response(f"Completed “{completed}”.", "happy")
    
        def _prompt_edit_saved_item(self, title, item_name, read_items, save_items):
            try:
                items = read_items()
            except (OSError, json.JSONDecodeError, ValueError) as error:
                self._show_menu_response(
                    f"I couldn't read your {item_name}s: {error}", "confused"
                )
                return
            if not items:
                self._show_menu_response(
                    f"There are no {item_name}s to edit yet.", "curious"
                )
                return
    
            choices = "\n".join(
                f"{index + 1}. {item}" for index, item in enumerate(items)
            )
            selected = simpledialog.askinteger(
                title,
                f"Choose the number of the {item_name} to edit:\n{choices}",
                minvalue=1,
                maxvalue=len(items),
                parent=self.chat_window or self.root,
            )
            if selected is None:
                return
    
            index = selected - 1
            updated = simpledialog.askstring(
                title,
                f"Update this {item_name}:",
                initialvalue=items[index],
                parent=self.chat_window or self.root,
            )
            if not updated or not updated.strip():
                return
            items[index] = updated.strip()
            try:
                save_items(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                self._show_menu_response(
                    f"I couldn't update your {item_name}: {error}", "confused"
                )
                return
            self._show_menu_response(f"Updated your {item_name}.", "happy")
    
        def _show_menu_response(self, message, mood):
            self._add_message(message, is_user=False)
            self._set_bubble(message)
            self._react(mood)
    
        def _build_file_menu(self, parent):
            file_menu = tk.Menu(
                parent,
                tearoff=False,
                bg=COLORS["panel"],
                fg=COLORS["text"],
                activebackground=COLORS["panel_light"],
                activeforeground=COLORS["accent"],
                bd=0,
                font=("Courier", 9),
            )
            file_menu.add_command(
                label="Open document...",
                command=lambda: self._handle_file_menu_action("open"),
            )
            file_menu.add_command(
                label="Save current document",
                command=lambda: self._handle_file_menu_action("save"),
            )
            file_menu.add_command(
                label="Close current document",
                command=lambda: self._handle_file_menu_action("close_document"),
            )
            file_menu.add_command(
                label="Close current window",
                command=lambda: self._handle_file_menu_action("close_window"),
            )
            file_menu.add_command(
                label="Close current application",
                command=lambda: self._handle_file_menu_action("close_application"),
            )
            file_menu.add_separator()
            self.window_menu = tk.Menu(
                file_menu,
                tearoff=False,
                bg=COLORS["panel"],
                fg=COLORS["text"],
                activebackground=COLORS["panel_light"],
                activeforeground=COLORS["accent"],
                bd=0,
                font=("Courier", 9),
            )
            file_menu.add_cascade(label="Current windows", menu=self.window_menu)
            file_menu.configure(postcommand=self._refresh_window_menu)
            return file_menu
    
        def _list_control_windows(self):
            if os.name != "nt":
                return []
    
            user32 = ctypes.windll.user32
            windows = []
    
            @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
            def collect_window(hwnd, _):
                hwnd = wintypes.HWND(hwnd)
                if not user32.IsWindowVisible(hwnd):
                    return True
                process_id = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
                if process_id.value == os.getpid():
                    return True
                title_length = user32.GetWindowTextLengthW(hwnd)
                if title_length <= 0:
                    return True
                title = ctypes.create_unicode_buffer(title_length + 1)
                user32.GetWindowTextW(hwnd, title, len(title))
                windows.append((hwnd.value, title.value))
                return True
    
            user32.EnumWindows(collect_window, 0)
            return windows
    
        def _refresh_window_menu(self):
            self.window_menu.delete(0, "end")
            windows = self._list_control_windows()
            if not windows:
                self.window_menu.add_command(
                    label="No other open windows", state="disabled"
                )
                return
            for hwnd, title in windows:
                prefix = "✓ " if hwnd == self.control_window else ""
                self.window_menu.add_command(
                    label=prefix + title,
                    command=lambda selected=hwnd: self._select_control_window(selected),
                )
    
        def _select_control_window(self, hwnd):
            self.control_window = hwnd
            windows = dict(self._list_control_windows())
            title = windows.get(hwnd, "selected window")
            self._add_message(
                f"All right, I've selected {title}. Try not to change your mind.",
                is_user=False,
            )
    
        def _get_control_window(self):
            if os.name != "nt":
                return None
            user32 = ctypes.windll.user32
            hwnd = wintypes.HWND(self.control_window or 0)
            if self.control_window and user32.IsWindow(hwnd):
                title_length = user32.GetWindowTextLengthW(hwnd)
                title = ctypes.create_unicode_buffer(title_length + 1)
                user32.GetWindowTextW(hwnd, title, len(title))
                return self.control_window, title.value or "selected window"
            self.control_window = None
            windows = self._list_control_windows()
            return windows[0] if windows else None
    
        def _open_document(self):
            path = filedialog.askopenfilename(
                title="Open document",
                filetypes=(
                    ("Documents", "*.doc *.docx *.odt *.pdf *.rtf *.txt"),
                    ("All files", "*.*"),
                ),
                parent=self.chat_window,
            )
            if not path:
                return ("No document selected. Changed your mind? Fair enough.", "curious")
            try:
                os.startfile(path)
            except OSError as error:
                return (
                    f"I couldn't open “{path}”: {error}. It has declined to "
                    "cooperate.",
                    "confused",
                )
            return (
                f"I'm opening {Path(path).name}. I'll try not to lose it for you.",
                "happy",
            )
    
        def _activate_control_window(
            self,
        ) -> tuple[
            Optional[tuple[int, str]], Optional[tuple[str, str]]
        ]:
            target = self._get_control_window()
            if target is None:
                return (
                    None,
                    (
                        "I couldn't find another open window. Choose one from "
                        "Tools > Files and windows.",
                        "confused",
                    ),
                )
            hwnd, title = target
            user32 = ctypes.windll.user32
            native_hwnd = wintypes.HWND(hwnd)
            user32.GetForegroundWindow.restype = wintypes.HWND
            user32.ShowWindow(native_hwnd, 9)
            user32.SetForegroundWindow(native_hwnd)
            foreground = user32.GetForegroundWindow()
            foreground_value = (
                foreground.value if hasattr(foreground, "value") else foreground
            )
            if foreground_value != hwnd:
                return None, (
                    f"I couldn't focus {title}; no command was sent.",
                    "confused",
                )
            return (hwnd, title), None
    
        def _send_document_shortcut(self, virtual_key, action) -> tuple[str, str]:
            if os.name != "nt":
                return (
                    "Window controls only work on Windows. The OS is being "
                    "uncooperative.",
                    "confused",
                )
            target, error = self._activate_control_window()
            if error is not None:
                return error
            if target is None:
                return (
                    "I couldn't choose a window. Select one under Tools > "
                    "Files and windows, then try again.",
                    "confused",
                )
            _hwnd, title = target
            user32 = ctypes.windll.user32
            control_key = 0x11
            key_up = 0x0002
            user32.keybd_event(control_key, 0, 0, 0)
            try:
                user32.keybd_event(virtual_key, 0, 0, 0)
                user32.keybd_event(virtual_key, 0, key_up, 0)
            finally:
                user32.keybd_event(control_key, 0, key_up, 0)
            return (
                f"I sent Ctrl+{chr(virtual_key)} to {title} to {action}. "
                "The application may still ask for confirmation, naturally.",
                "happy",
            )
    
        def _close_control_window(self, description):
            if os.name != "nt":
                return (
                    "Window controls only work on Windows. A rare limitation "
                    "even I can't fix.",
                    "confused",
                )
            target = self._get_control_window()
            if target is None:
                return (
                    "I couldn't find another open window. Choose one from "
                    "Tools > Files and windows.",
                    "confused",
                )
            hwnd, title = target
            if not ctypes.windll.user32.PostMessageW(
                wintypes.HWND(hwnd), 0x0010, 0, 0
            ):
                error = ctypes.WinError()
                return (
                    f"I couldn't close {title}: {error}. It seems to have other plans.",
                    "confused",
                )
            return (
                f"Asked {title} to close {description}. Let's see if it listens.",
                "happy",
            )
    
        def _save_current_document(self):
            return self._send_document_shortcut(ord("S"), "save")
    
        def _close_current_document(self):
            return self._send_document_shortcut(ord("W"), "close")
    
        def _close_current_window(self):
            return self._close_control_window("the current window")
    
        def _close_current_application(self):
            return self._close_control_window("the current application window")
    
        def _handle_file_menu_action(self, action):
            response = {
                "open": self._open_document,
                "save": self._save_current_document,
                "close_document": self._close_current_document,
                "close_window": self._close_current_window,
                "close_application": self._close_current_application,
            }[action]()
            self._add_message(response[0], is_user=False)
            self._set_bubble(response[0])
            self._react(response[1])
    
        def _build_conversation(self, parent):
            conversation = tk.Frame(parent, bg=COLORS["background"])
            messages_canvas = tk.Canvas(
                conversation, bg=COLORS["background"], highlightthickness=0
            )
            self.messages_canvas = messages_canvas
            scrollbar = tk.Scrollbar(
                conversation,
                command=messages_canvas.yview,
                width=14,
                bg=COLORS["panel"],
                troughcolor=COLORS["panel_light"],
                activebackground=COLORS["accent"],
                highlightthickness=0,
                bd=0,
            )
            messages_canvas.configure(yscrollcommand=scrollbar.set)
            scrollbar.pack(side="right", fill="y")
            messages_canvas.pack(side="left", fill="both", expand=True)
            messages_frame = tk.Frame(messages_canvas, bg=COLORS["background"])
            self.messages_frame = messages_frame
            self.messages_window = messages_canvas.create_window(
                (0, 0), window=messages_frame, anchor="nw"
            )
            messages_frame.bind("<Configure>", self._update_scroll_region)
            messages_canvas.bind("<Configure>", self._resize_messages)
            self._bind_chat_scroll(conversation)
            self._add_message(
                "Hi, I'm Edgar. I can help with a few things while we're offline. "
                "Try a command or open Tools above; miracles remain out of scope.",
                is_user=False,
            )
            return conversation
    
        def _build_chat_input(self, parent):
            input_area = tk.Frame(parent, bg=COLORS["panel"], padx=12, pady=10)
            input_area.grid_columnconfigure(0, weight=1)
            input_row = tk.Frame(input_area, bg=COLORS["panel"])
            input_row.pack(fill="x")
            self.message_entry = tk.Entry(
                input_row,
                bg=COLORS["panel_light"],
                fg=COLORS["text"],
                insertbackground=COLORS["text"],
                relief="flat",
                font=("Courier", 10),
            )
            self.message_entry.pack(
                side="left", fill="x", expand=True, ipady=9, padx=(0, 8)
            )
            self.message_entry.bind("<Return>", self._on_return)
            tk.Button(
                input_row,
                text="Send",
                command=lambda: self._submit_text(),
                bg=COLORS["accent"],
                fg=COLORS["background"],
                activebackground="#e7c96f",
                activeforeground=COLORS["background"],
                bd=0,
                padx=14,
                pady=8,
                font=("Courier", 9, "bold"),
                cursor="hand2",
            ).pack(side="right")
            tk.Label(
                input_area,
                text='Try "hello" or "what can you do?"',
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=("Courier", 7),
            ).pack(anchor="w", pady=(8, 0))
            return input_area
    
        def _update_scroll_region(self, _event):
            if self.messages_canvas is not None:
                was_at_bottom = self.messages_canvas.yview()[1] >= 0.999
                self.messages_canvas.configure(
                    scrollregion=self.messages_canvas.bbox("all")
                )
                if was_at_bottom:
                    self.messages_canvas.yview_moveto(1)
    
        def _resize_messages(self, event):
            if self.messages_canvas is not None:
                self.messages_canvas.itemconfigure(
                    self.messages_window, width=event.width
                )
    
        def _bind_chat_scroll(self, widget):
            bindtags = widget.bindtags()
            if self.chat_scroll_tag not in bindtags:
                widget.bindtags((self.chat_scroll_tag,) + bindtags)
            for child in widget.winfo_children():
                self._bind_chat_scroll(child)
    
        def _on_chat_mousewheel(self, event):
            if self.messages_canvas is None:
                return
            if event.num == 4:
                units = -3
            elif event.num == 5:
                units = 3
            else:
                units = -int(event.delta / 120) * 3
                if units == 0 and event.delta:
                    units = -1 if event.delta > 0 else 1
            self.messages_canvas.yview_scroll(units, "units")
            return "break"
    
        def _add_message(self, text, is_user):
            if (
                self.messages_frame is None
                or self.chat_window is None
                or not self.chat_window.winfo_exists()
            ):
                return
    
            row = tk.Frame(self.messages_frame, bg=COLORS["background"])
            row.pack(fill="x", padx=8, pady=4)
            has_access_errors = (
                not is_user and ACCESS_ERRORS_MARKER in text
            )
            if not is_user and has_access_errors:
                message_text, _, error_text = text.partition(ACCESS_ERRORS_MARKER)
                bubble = tk.Frame(row, bg=COLORS["assistant_bubble"])
                bubble.pack(side="left", anchor="w")
                for line in message_text.splitlines():
                    tk.Label(
                        bubble,
                        text=line,
                        justify="left",
                        anchor="w",
                        wraplength=275,
                        bg=COLORS["assistant_bubble"],
                        fg=COLORS["text"],
                        padx=11,
                        pady=4,
                        font=("Courier", 9),
                    ).pack(fill="x")
                if has_access_errors:
                    self._add_access_error_list(bubble, error_text.splitlines())
                self._bind_chat_scroll(row)
                return
    
            bubble = tk.Label(
                row,
                text=text,
                justify="left",
                wraplength=275,
                bg=COLORS["user_bubble"] if is_user else COLORS["assistant_bubble"],
                fg=COLORS["text"],
                padx=11,
                pady=8,
                font=("Courier", 9),
                relief="solid",
                bd=1,
            )
            bubble.pack(side="right" if is_user else "left", anchor="e" if is_user else "w")
            bubble.bind(
                "<Configure>",
                lambda event: event.widget.configure(
                    wraplength=max(160, min(275, event.width))
                ),
            )
            self._bind_chat_scroll(row)
    
        def _add_search_result_list(self, parent, context):
            results_frame = tk.Frame(parent, bg=COLORS["assistant_bubble"])
            results_frame.pack(fill="x", padx=8, pady=(0, 4))
            results_frame.grid_columnconfigure(0, weight=1)
            results_frame.grid_rowconfigure(0, weight=1)
    
            results = tk.Text(
                results_frame,
                width=38,
                height=8,
                wrap="none",
                bg=COLORS["assistant_bubble"],
                fg=COLORS["text"],
                insertwidth=0,
                relief="flat",
                bd=0,
                font=("Courier", 9),
                cursor="xterm",
            )
            vertical_scrollbar = tk.Scrollbar(
                results_frame,
                orient="vertical",
                command=results.yview,
                width=12,
            )
            horizontal_scrollbar = tk.Scrollbar(
                results_frame,
                orient="horizontal",
                command=results.xview,
            )
            results.configure(
                xscrollcommand=horizontal_scrollbar.set,
                yscrollcommand=vertical_scrollbar.set,
            )
            results.grid(row=0, column=0, sticky="nsew")
            vertical_scrollbar.grid(row=0, column=1, sticky="ns")
            horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
            results.configure(state="normal")
            results.tag_configure(
                "file_path",
                foreground=COLORS["accent"],
                underline=True,
            )
    
            def open_result(event):
                line_number = int(
                    event.widget.index(f"@{event.x},{event.y}").split(".", 1)[0]
                )
                paths = context["paths"]
                if 1 <= line_number <= len(paths):
                    self._open_file_link(Path(paths[line_number - 1]))
                return "break"
    
            def copy_selection():
                try:
                    selected_text = results.get("sel.first", "sel.last")
                except tk.TclError:
                    return
                results.clipboard_clear()
                results.clipboard_append(selected_text)
    
            def select_all(_event=None):
                results.tag_add("sel", "1.0", "end-1c")
                return "break"
    
            def prevent_edit(event):
                if event.state & 0x4:
                    if event.keysym.lower() == "c":
                        copy_selection()
                        return "break"
                    if event.keysym.lower() == "a":
                        return select_all()
                if event.keysym in {
                    "Left",
                    "Right",
                    "Up",
                    "Down",
                    "Home",
                    "End",
                    "Prior",
                    "Next",
                    "Shift_L",
                    "Shift_R",
                    "Control_L",
                    "Control_R",
                    "Alt_L",
                    "Alt_R",
                }:
                    return None
                return "break"
    
            context_menu = tk.Menu(results, tearoff=False)
            context_menu.add_command(label="Copy", command=copy_selection)
            context_menu.add_command(label="Select all", command=select_all)
    
            def show_context_menu(event):
                context_menu.tk_popup(event.x_root, event.y_root)
                context_menu.grab_release()
                return "break"
    
            results.bind("<KeyPress>", prevent_edit)
            results.bind("<<Paste>>", lambda _event: "break")
            results.bind("<<Cut>>", lambda _event: "break")
            results.bind("<Button-2>", lambda _event: "break")
            results.bind("<Button-3>", show_context_menu)
            results.tag_bind("file_path", "<Double-Button-1>", open_result)
            results.bind("<MouseWheel>", self._on_search_results_mousewheel)
            results.bind("<Button-4>", self._on_search_results_mousewheel)
            results.bind("<Button-5>", self._on_search_results_mousewheel)
            self._bind_chat_scroll(results_frame)
            bindtags = results.bindtags()
            results.bindtags((bindtags[1], bindtags[0]) + bindtags[2:])
            return results
    
        @staticmethod
        def _on_search_results_mousewheel(event):
            if event.num == 4:
                units = -3
            elif event.num == 5:
                units = 3
            else:
                units = -int(event.delta / 120) * 3
                if units == 0 and event.delta:
                    units = -1 if event.delta > 0 else 1
            event.widget.yview_scroll(units, "units")
            return "break"
    
        def _add_access_error_list(self, parent, errors):
            if not errors:
                return None, None, None
    
            details = tk.Frame(parent, bg=COLORS["assistant_bubble"])
    
            def add_unrendered_errors():
                for error in errors[len(details.winfo_children()):]:
                    tk.Label(
                        details,
                        text=error,
                        justify="left",
                        anchor="w",
                        wraplength=250,
                        bg=COLORS["assistant_bubble"],
                        fg=COLORS["muted"],
                        padx=18,
                        pady=3,
                        font=("Courier", 8),
                    ).pack(fill="x")
                self._bind_chat_scroll(details)
    
            def toggle_details():
                if details.winfo_manager():
                    details.pack_forget()
                    toggle_button.configure(
                        text=f"Access errors ({len(errors)})  ▸"
                    )
                else:
                    add_unrendered_errors()
                    details.pack(fill="x")
                    toggle_button.configure(
                        text=f"Access errors ({len(errors)})  ▾"
                    )
    
            toggle_button = tk.Button(
                parent,
                text=f"Access errors ({len(errors)})  ▸",
                command=toggle_details,
                anchor="w",
                bg=COLORS["panel_light"],
                fg=COLORS["muted"],
                activebackground=COLORS["user_bubble"],
                activeforeground=COLORS["text"],
                bd=0,
                padx=11,
                pady=4,
                font=("Courier", 8),
                cursor="hand2",
            )
            toggle_button.pack(fill="x")
            return toggle_button, details, add_unrendered_errors
    
        def _hide_chat(self):
            if self.chat_window is not None and self.chat_window.winfo_exists():
                self.chat_window.withdraw()
                self._schedule_random_behavior()