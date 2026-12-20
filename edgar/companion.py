# Contains Edgar's complete companion implementation.

from .dependencies import *
from .settings import *
from .response_data import *
from .file_index import FileIndexService


class EdgarCompanion:
    # Window setup and sprite assets
    def __init__(self):
        self.root = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
        self.chat_scroll_tag = f"EdgarChatScroll{id(self)}"
        self.root.bind_class(
            self.chat_scroll_tag, "<MouseWheel>", self._on_chat_mousewheel
        )
        self.root.bind_class(
            self.chat_scroll_tag, "<Button-4>", self._on_chat_mousewheel
        )
        self.root.bind_class(
            self.chat_scroll_tag, "<Button-5>", self._on_chat_mousewheel
        )
        self.root.title("Edgar")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANSPARENT_COLOR)
        self.root.wm_attributes("-transparentcolor", TRANSPARENT_COLOR)

        self.sprite_frames = self._load_sprites()
        self.current_animation = "idle"
        self.current_frame = 0
        self.animation_job = None
        self.animation_deadline = None
        self.behavior_job = None
        self.movement_job = None
        self.movement_target_x = None
        self.movement_target_y = None
        self.travel_mode = None
        self.travel_on_complete = None
        self.timer_jobs = set()
        self.reminder_jobs = set()
        self.search_queue = queue.Queue()
        self.search_page_queue = queue.Queue()
        self.search_in_progress = False
        self.search_progress_job = None
        self.search_page_job = None
        self.search_index_job = None
        self.search_generation = 0
        self.active_search = None
        self.search_phase = 0
        self.idle_text_job = None
        self.drag_origin = None
        self.chat_window = None
        self.messages_frame = None
        self.messages_canvas = None
        self.message_entry = None
        self.control_window = None
        self.tools_window = None
        self.chat_conversation_frame = None
        self.chat_input_frame = None
        self.tools_screen_frame = None
        self.notes_screen_frame = None
        self.checklist_screen_frame = None
        self.checklist_screen_content = None

        screen_x = max(0, self.root.winfo_screenwidth() - COMPANION_WIDTH - 20)
        screen_y = max(0, self.root.winfo_screenheight() - 350)
        self.root.geometry(f"{COMPANION_WIDTH}x300+{screen_x}+{screen_y}")

        self.canvas = tk.Canvas(
            self.root,
            width=COMPANION_WIDTH,
            height=300,
            bg=TRANSPARENT_COLOR,
            highlightthickness=0,
            cursor="hand2",
        )
        self.canvas.pack()
        self._draw_companion()

        self.canvas.bind("<ButtonPress-1>", self._start_drag)
        self.canvas.bind("<B1-Motion>", self._drag)
        self.canvas.bind("<ButtonRelease-1>", self._finish_drag)
        self.canvas.bind("<Button-3>", self._show_context_menu)
        self.root.bind("<Escape>", lambda _event: self.close())
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.context_menu = tk.Menu(self.root, tearoff=False)
        self.context_menu.add_command(
            label="Open Edgar's assistant", command=self.open_chat
        )
        self.always_on_top = tk.BooleanVar(value=True)
        self.context_menu.add_checkbutton(
            label="Always on top",
            variable=self.always_on_top,
            command=self._toggle_topmost,
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Exit", command=self.close)

        self.file_index = FileIndexService(INDEX_DATABASE)
        search_roots, search_root_errors = self._available_search_roots()
        self.file_index.start(search_roots, search_root_errors)

        self._greet()

    def _load_sprites(self):
        sprites = {}
        sprite_paths = sorted(SPRITE_DIR.glob("*.png"))
        if not sprite_paths:
            raise FileNotFoundError(f"No Edgar sprites found in {SPRITE_DIR}")
        for path in sprite_paths:
            with Image.open(path) as source:
                image = source.convert("RGBA")
            image.thumbnail((190, 190), Image.Resampling.LANCZOS)
            alpha_mask = image.getchannel("A").convert(
                "1", dither=Image.Dither.NONE
            ).convert("L")
            keyed_image = Image.new("RGB", image.size, (255, 0, 255))
            keyed_image.paste(image.convert("RGB"), mask=alpha_mask)
            sprites[path.stem] = ImageTk.PhotoImage(keyed_image)

        required_sprites = {
            frame for frames in ANIMATIONS.values() for frame in frames
        }
        missing_sprites = sorted(required_sprites - sprites.keys())
        if missing_sprites:
            raise FileNotFoundError(
                f"Required Edgar sprites are missing: {', '.join(missing_sprites)}"
            )
        return sprites

    def _draw_companion(self):
        self.bubble_shape = self.canvas.create_polygon(
            *self._bubble_points(70),
            fill=COLORS["panel"],
            smooth=True,
            outline=COLORS["user_bubble"],
            width=1,
        )
        self.bubble_text = self.canvas.create_text(
            COMPANION_WIDTH // 2,
            20,
            text="Hello. What can I do for you?",
            width=TEXT_WIDTH,
            anchor="n",
            justify="center",
            fill=COLORS["text"],
            font=("Courier", 9),
        )
        self.sprite_item = self.canvas.create_image(
            0, 0, image=self.sprite_frames["Idle_1"]
        )
        self._layout_bubble()

    # Companion layout and mouse controls
    def _bubble_points(self, bottom):
        center = COMPANION_WIDTH // 2
        left = 12
        right = COMPANION_WIDTH - 12
        top = 10
        return (
            left + 14, top,
            right - 14, top,
            right, top + 12,
            right, bottom - 12,
            right - 14, bottom,
            center + 12, bottom,
            center, bottom + 12,
            center - 12, bottom,
            left + 14, bottom,
            left, bottom - 12,
            left, top + 12,
        )

    def _layout_bubble(self):
        self.root.update_idletasks()
        text_bounds = self.canvas.bbox(self.bubble_text)
        if text_bounds is None:
            return

        bubble_bottom = text_bounds[3] + 10
        sprite_top = bubble_bottom + 18
        sprite_center_y = sprite_top + SPRITE_SIZE // 2
        canvas_height = sprite_top + SPRITE_SIZE + 16

        self.canvas.coords(
            self.bubble_shape, *self._bubble_points(bubble_bottom)
        )
        self.canvas.coords(
            self.sprite_item, COMPANION_WIDTH // 2, sprite_center_y
        )
        self.canvas.configure(height=canvas_height)

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = min(self.root.winfo_x(), max(0, screen_width - COMPANION_WIDTH))
        y = min(
            self.root.winfo_y(),
            max(0, screen_height - canvas_height - 20),
        )
        self.root.geometry(
            f"{COMPANION_WIDTH}x{canvas_height}+{x}+{y}"
        )

    def _start_drag(self, event):
        self._cancel_behavior()
        self._stop_travel()
        self._play_animation("idle", loop=True)
        self.drag_origin = (
            event.x_root,
            event.y_root,
            self.root.winfo_x(),
            self.root.winfo_y(),
        )

    def _drag(self, event):
        if self.drag_origin is None:
            return
        start_x, start_y, window_x, window_y = self.drag_origin
        x = window_x + event.x_root - start_x
        y = window_y + event.y_root - start_y
        self.root.geometry(f"+{x}+{y}")

    def _finish_drag(self, event):
        if self.drag_origin is None:
            return
        start_x, start_y, _window_x, _window_y = self.drag_origin
        was_click = abs(event.x_root - start_x) < 5 and abs(event.y_root - start_y) < 5
        self.drag_origin = None
        if was_click:
            self._greet()
            self.open_chat(preserve_reaction=True)
        else:
            self._schedule_random_behavior()

    def _show_context_menu(self, event):
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def _toggle_topmost(self):
        self.root.attributes("-topmost", self.always_on_top.get())
        if self.chat_window is not None and self.chat_window.winfo_exists():
            self.chat_window.attributes("-topmost", self.always_on_top.get())

    def _set_bubble(self, text, schedule_idle=True):
        if self.idle_text_job is not None:
            self.root.after_cancel(self.idle_text_job)
            self.idle_text_job = None
        self.canvas.itemconfigure(self.bubble_text, text=text)
        self._layout_bubble()
        if schedule_idle:
            self.idle_text_job = self.root.after(
                random.randint(*RETURN_TO_IDLE_DELAY_MS),
                self._return_to_idle_text,
            )

    def _return_to_idle_text(self):
        self.idle_text_job = None
        search_is_active = self.search_in_progress or (
            self.active_search is not None
            and (
                self.active_search.get("indexing", False)
                or self.active_search.get("page_in_progress", False)
            )
        )
        if search_is_active:
            self.idle_text_job = self.root.after(
                random.randint(*RETURN_TO_IDLE_DELAY_MS),
                self._return_to_idle_text,
            )
            return
        self._set_bubble(random.choice(RETURN_TO_IDLE_PHRASES), schedule_idle=False)

    # Animation playback and autonomous movement
    def _play_animation(
        self, name, loop=False, delay=None, duration=None, on_complete=None
    ):
        if self.animation_job is not None:
            self.root.after_cancel(self.animation_job)
            self.animation_job = None
        if delay is None:
            delay = ANIMATION_FRAME_DELAYS[name]
        if duration is None:
            duration = ANIMATION_DURATIONS[name]
        self.current_animation = name
        self.current_frame = 0
        self.animation_deadline = (
            time.monotonic() + duration / 1000 if duration is not None else None
        )
        self._animate(loop, delay, on_complete)

    def _animate(self, loop, delay, on_complete):
        if (
            self.animation_deadline is not None
            and time.monotonic() >= self.animation_deadline
        ):
            self.animation_job = None
            self.animation_deadline = None
            if on_complete is not None:
                on_complete()
            return

        frames = ANIMATIONS[self.current_animation]
        if self.current_frame >= len(frames):
            if loop:
                self.current_frame = 0
            elif self.animation_deadline is not None:
                remaining = max(
                    1,
                    int((self.animation_deadline - time.monotonic()) * 1000),
                )
                self.animation_job = self.root.after(
                    min(delay, remaining),
                    self._animate,
                    loop,
                    delay,
                    on_complete,
                )
                return
            else:
                self.animation_job = None
                if on_complete is not None:
                    on_complete()
                return

        frame_name = frames[self.current_frame]
        self.canvas.itemconfigure(self.sprite_item, image=self.sprite_frames[frame_name])
        self.current_frame += 1
        self.animation_job = self.root.after(
            delay, self._animate, loop, delay, on_complete
        )

    def _chat_is_open(self):
        return (
            self.chat_window is not None
            and self.chat_window.winfo_exists()
            and self.chat_window.state() != "withdrawn"
        )

    def _cancel_behavior(self):
        if self.behavior_job is not None:
            self.root.after_cancel(self.behavior_job)
            self.behavior_job = None

    def _stop_travel(self):
        if self.movement_job is not None:
            self.root.after_cancel(self.movement_job)
            self.movement_job = None
        self.movement_target_x = None
        self.movement_target_y = None
        self.travel_mode = None
        self.travel_on_complete = None

    def _schedule_random_behavior(self, delay=None):
        if (
            self._chat_is_open()
            or self.drag_origin is not None
            or self.travel_mode is not None
        ):
            return
        self._cancel_behavior()
        if delay is None:
            delay = random.randint(9000, 16000)
        self.behavior_job = self.root.after(delay, self._run_random_behavior)

    def _run_random_behavior(self):
        self.behavior_job = None
        if self._chat_is_open() or self.drag_origin is not None:
            return
        if random.random() < 0.25:
            self._start_travel(random.choice(("walk", "run")))
            return

        animation = random.choice(AUTONOMOUS_ANIMATIONS)
        duration = ANIMATION_DURATIONS[animation]
        if duration is not None:
            variation = max(250, duration // 5)
            duration = random.randint(
                max(250, duration - variation), duration + variation
            )
        self._play_animation(
            animation,
            loop=animation in LOOPING_ANIMATIONS,
            duration=duration,
            on_complete=(
                None if animation == "sleep" else self._finish_behavior
            ),
        )

    def _start_travel(self, mode, on_complete=None, target=None):
        self._cancel_behavior()
        self._stop_travel()
        max_x = max(0, self.root.winfo_screenwidth() - self.root.winfo_width())
        max_y = max(0, self.root.winfo_screenheight() - self.root.winfo_height())
        if target is None:
            target_x = random.randint(0, max_x)
            target_y = random.randint(0, max_y)
        else:
            target_x, target_y = target

        self.travel_mode = mode
        self.travel_on_complete = on_complete
        self.movement_target_x = target_x
        self.movement_target_y = target_y
        self._play_animation(mode, loop=True)
        self._move_step()

    def _move_step(self):
        if (
            self.travel_mode is None
            or self.movement_target_x is None
            or self.movement_target_y is None
        ):
            return

        step = 5 if self.travel_mode == "walk" else 12
        current_x = self.root.winfo_x()
        current_y = self.root.winfo_y()
        distance_x = self.movement_target_x - current_x
        distance_y = self.movement_target_y - current_y
        distance = (distance_x ** 2 + distance_y ** 2) ** 0.5
        if distance <= step:
            next_x = self.movement_target_x
            next_y = self.movement_target_y
        else:
            next_x = round(current_x + distance_x / distance * step)
            next_y = round(current_y + distance_y / distance * step)

        self.root.geometry(f"+{next_x}+{next_y}")
        if next_x == self.movement_target_x and next_y == self.movement_target_y:
            self.movement_job = None
            self.movement_target_x = None
            self.movement_target_y = None
            self.travel_mode = None
            on_complete = self.travel_on_complete
            self.travel_on_complete = None
            if on_complete is None:
                self._finish_behavior()
            else:
                on_complete()
            return

        delay = 35 if self.travel_mode == "walk" else 25
        self.movement_job = self.root.after(delay, self._move_step)

    def _finish_behavior(self):
        self._play_animation("idle", loop=True)
        self._schedule_random_behavior()

    def _react(self, mood="idle"):
        self._cancel_behavior()
        if mood in {"walk", "run", "fly"}:
            self._start_travel(mood)
            return
        self._stop_travel()
        if mood == "idle":
            self._play_animation("idle", loop=True)
            self._schedule_random_behavior()
            return
        if mood == "sleep":
            self._play_animation("sleep", loop=True)
            return
        self._play_animation(
            mood,
            loop=mood in LOOPING_ANIMATIONS,
            on_complete=self._finish_behavior,
        )

    def _greet(self):
        greeting = random.choice(LOCAL_RESPONSES["greetings"].replies)
        self._set_bubble(greeting)
        self._react("happy")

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
        chat_window.geometry("520x480")
        chat_window.minsize(380, 360)
        chat_window.configure(bg=COLORS["background"])
        chat_window.grid_columnconfigure(0, weight=1)
        chat_window.grid_rowconfigure(2, weight=1)
        chat_window.attributes("-topmost", self.always_on_top.get())
        chat_window.protocol("WM_DELETE_WINDOW", self._hide_chat)

        header = self._build_chat_header(chat_window)
        quick_actions = self._build_quick_actions(chat_window)
        conversation = self._build_conversation(chat_window)
        input_area = self._build_chat_input(chat_window)
        self.chat_conversation_frame = conversation
        self.chat_input_frame = input_area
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
            label="Delete note...", command=self._prompt_delete_note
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
        tk.Button(
            quick_actions,
            text="Chat",
            command=self._show_chat_screen,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["panel_light"],
            activeforeground=COLORS["accent"],
            bd=0,
            padx=12,
            pady=6,
            font=("Courier", 9, "bold"),
            cursor="hand2",
        ).pack(side="left")
        tk.Button(
            quick_actions,
            text="Tools",
            command=self._open_tools_screen,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["panel_light"],
            activeforeground=COLORS["accent"],
            bd=0,
            padx=12,
            pady=6,
            font=("Courier", 9, "bold"),
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))
        tk.Button(
            quick_actions,
            text="Notes",
            command=self._open_notes_screen,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["panel_light"],
            activeforeground=COLORS["accent"],
            bd=0,
            padx=12,
            pady=6,
            font=("Courier", 9, "bold"),
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))
        tk.Button(
            quick_actions,
            text="Checklist",
            command=self._open_checklist_screen,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["panel_light"],
            activeforeground=COLORS["accent"],
            bd=0,
            padx=12,
            pady=6,
            font=("Courier", 9, "bold"),
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))
        return quick_actions

    def _show_tools_menu(self, button):
        self._open_tools_screen()

    def _open_tools_screen(self):
        if self.chat_window is None or not self.chat_window.winfo_exists():
            self.open_chat(preserve_reaction=True)
        if self.notes_screen_frame is not None and self.notes_screen_frame.winfo_exists():
            self.notes_screen_frame.grid_remove()
        if self.checklist_screen_frame is not None and self.checklist_screen_frame.winfo_exists():
            self.checklist_screen_frame.grid_remove()
        if self.chat_conversation_frame is not None:
            self.chat_conversation_frame.grid_remove()
        if self.chat_input_frame is not None:
            self.chat_input_frame.grid_remove()

        if self.tools_screen_frame is not None and self.tools_screen_frame.winfo_exists():
            self.tools_screen_frame.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 8))
            self._refresh_tools_screen()
            return

        screen = tk.Frame(self.chat_window, bg=COLORS["background"])
        self.tools_screen_frame = screen
        screen.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 8))
        screen.columnconfigure(0, weight=1)
        screen.rowconfigure(3, weight=1)

        tk.Label(
            screen,
            text="TOOLS",
            bg=COLORS["background"],
            fg=COLORS["accent"],
            font=("Courier", 16, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 2))
        tk.Label(
            screen,
            text="Run a built-in tool or add a program from your computer.",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Courier", 9),
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 10))

        drop = tk.Frame(
            screen,
            bg=COLORS["panel_light"],
            highlightbackground=COLORS["accent"],
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        drop.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        drop.columnconfigure(0, weight=1)
        tk.Label(
            drop,
            text="ADD A PROGRAM OR FILE",
            bg=COLORS["panel_light"],
            fg=COLORS["text"],
            font=("Courier", 10, "bold"),
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            drop,
            text="Insert a file here using Browse.",
            bg=COLORS["panel_light"],
            fg=COLORS["muted"],
            font=("Courier", 9),
        ).grid(row=1, column=0, sticky="w", pady=(3, 8))
        tk.Button(
            drop,
            text="Browse...",
            command=self._browse_custom_tool,
            bg=COLORS["accent"],
            fg=COLORS["background"],
            activebackground=COLORS["text"],
            bd=0,
            padx=10,
            pady=5,
            font=("Courier", 9, "bold"),
            cursor="hand2",
        ).grid(row=0, column=1, rowspan=2, padx=(12, 0))

        if TkinterDnD is not None:
            try:
                drop.drop_target_register(DND_FILES)
                drop.dnd_bind("<<Drop>>", self._on_tool_drop)
                for child in drop.winfo_children():
                    child.drop_target_register(DND_FILES)
                    child.dnd_bind("<<Drop>>", self._on_tool_drop)
            except tk.TclError:
                pass

        list_frame = tk.Frame(screen, bg=COLORS["background"])
        list_frame.grid(row=3, column=0, sticky="nsew", padx=18, pady=(0, 14))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)
        canvas = tk.Canvas(
            list_frame, bg=COLORS["background"], highlightthickness=0
        )
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        content = tk.Frame(canvas, bg=COLORS["background"])
        content_window = canvas.create_window((0, 0), window=content, anchor="nw")
        content.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(content_window, width=event.width),
        )
        self.tools_screen_content = content
        self._refresh_tools_screen()

    def _show_chat_screen(self):
        if self.chat_window is None or not self.chat_window.winfo_exists():
            self.open_chat(preserve_reaction=True)
            return
        if self.tools_screen_frame is not None:
            self.tools_screen_frame.grid_remove()
        if self.checklist_screen_frame is not None:
            self.checklist_screen_frame.grid_remove()
        if self.notes_screen_frame is not None:
            self.notes_screen_frame.grid_remove()
        if self.chat_conversation_frame is not None:
            self.chat_conversation_frame.grid(
                row=2, column=0, sticky="nsew", padx=10, pady=(0, 8)
            )
        if self.chat_input_frame is not None:
            self.chat_input_frame.grid(row=3, column=0, sticky="ew")
        self.chat_window.lift()

    def _open_notes_screen(self):
        if self.chat_window is None or not self.chat_window.winfo_exists():
            self.open_chat(preserve_reaction=True)
        if self.tools_screen_frame is not None:
            self.tools_screen_frame.grid_remove()
        if self.checklist_screen_frame is not None:
            self.checklist_screen_frame.grid_remove()
        if self.chat_conversation_frame is not None:
            self.chat_conversation_frame.grid_remove()
        if self.chat_input_frame is not None:
            self.chat_input_frame.grid_remove()

        if self.notes_screen_frame is None or not self.notes_screen_frame.winfo_exists():
            screen = tk.Frame(
                self.chat_window, bg=COLORS["background"], padx=12, pady=8
            )
            self.notes_screen_frame = screen
            screen.columnconfigure(0, weight=1)
            screen.rowconfigure(2, weight=1)
            tk.Label(
                screen,
                text="NOTEPAD",
                bg=COLORS["background"],
                fg=COLORS["accent"],
                font=("Courier", 14, "bold"),
            ).grid(row=0, column=0, sticky="w")
            tk.Label(
                screen,
                text="Edits save automatically. One note per line.",
                bg=COLORS["background"],
                fg=COLORS["muted"],
                font=("Courier", 9),
            ).grid(row=1, column=0, sticky="w", pady=(2, 8))
            text = tk.Text(
                screen,
                wrap="word",
                bg=COLORS["panel"],
                fg=COLORS["text"],
                insertbackground=COLORS["accent"],
                selectbackground=COLORS["panel_light"],
                font=("Courier", 10),
                padx=10,
                pady=10,
                relief="flat",
            )
            text.grid(row=2, column=0, sticky="nsew")
            text.bind("<<Modified>>", self._save_notepad_modified)
            self.notes_text = text
            buttons = tk.Frame(screen, bg=COLORS["background"])
            buttons.grid(row=3, column=0, sticky="e", pady=(8, 0))
            tk.Button(
                buttons,
                text="Save",
                command=self._save_notepad,
                bg=COLORS["accent"],
                fg=COLORS["background"],
                bd=0,
                padx=10,
                pady=5,
                font=("Courier", 9, "bold"),
                cursor="hand2",
            ).pack(side="left")
            tk.Button(
                buttons,
                text="Delete All",
                command=self._delete_all_notes,
                bg=COLORS["panel_light"],
                fg=COLORS["text"],
                bd=0,
                padx=10,
                pady=5,
                font=("Courier", 9),
                cursor="hand2",
            ).pack(side="left", padx=(6, 0))

        self.notes_screen_frame.grid(
            row=2, column=0, sticky="nsew", padx=10, pady=(0, 8)
        )
        try:
            notes = self._read_notes()
        except (OSError, json.JSONDecodeError, ValueError) as error:
            notes = []
            messagebox.showerror(
                "Couldn't read notes",
                str(error),
                parent=self.chat_window,
            )
        self.notes_text.delete("1.0", "end")
        if notes:
            self.notes_text.insert("1.0", "\n".join(notes))
        self.notes_text.edit_modified(False)
        self.notes_text.focus_set()
        self.chat_window.lift()

    def _save_notepad_modified(self, _event=None):
        if getattr(self, "notes_text", None) is not None:
            if self.notes_text.edit_modified():
                self._save_notepad(show_message=False)
                self.notes_text.edit_modified(False)

    def _save_notepad(self, show_message=True):
        if getattr(self, "notes_text", None) is None:
            return
        text = self.notes_text.get("1.0", "end-1c")
        notes = [line.strip() for line in text.splitlines() if line.strip()]
        try:
            self._save_notes(notes)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            if show_message:
                messagebox.showerror(
                    "Couldn't save notes", str(error), parent=self.chat_window
                )
            return
        if show_message:
            self._show_menu_response("Saved your notes.", "happy")

    def _delete_all_notes(self):
        if not messagebox.askyesno(
            "Delete all notes",
            "Delete every note?",
            parent=self.chat_window,
        ):
            return
        try:
            self._save_notes([])
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't delete notes", str(error), parent=self.chat_window
            )
            return
        self.notes_text.delete("1.0", "end")
        self.notes_text.edit_modified(False)
        self._show_menu_response("Deleted all notes.", "happy")

    def _open_checklist_screen(self):
        if self.chat_window is None or not self.chat_window.winfo_exists():
            self.open_chat(preserve_reaction=True)
        if self.tools_screen_frame is not None:
            self.tools_screen_frame.grid_remove()
        if self.notes_screen_frame is not None:
            self.notes_screen_frame.grid_remove()
        if self.chat_conversation_frame is not None:
            self.chat_conversation_frame.grid_remove()
        if self.chat_input_frame is not None:
            self.chat_input_frame.grid_remove()

        if (
            self.checklist_screen_frame is None
            or not self.checklist_screen_frame.winfo_exists()
        ):
            screen = tk.Frame(
                self.chat_window, bg=COLORS["background"], padx=12, pady=8
            )
            self.checklist_screen_frame = screen
            screen.columnconfigure(0, weight=1)
            screen.rowconfigure(3, weight=1)

            tk.Label(
                screen,
                text="CHECKLIST",
                bg=COLORS["background"],
                fg=COLORS["accent"],
                font=("Courier", 14, "bold"),
            ).grid(row=0, column=0, sticky="w")
            tk.Label(
                screen,
                text="Add, edit, or complete items. Changes save automatically.",
                bg=COLORS["background"],
                fg=COLORS["muted"],
                font=("Courier", 9),
            ).grid(row=1, column=0, sticky="w", pady=(2, 8))

            add_row = tk.Frame(screen, bg=COLORS["background"])
            add_row.grid(row=2, column=0, sticky="ew", pady=(0, 8))
            add_row.columnconfigure(0, weight=1)
            add_entry = tk.Entry(
                add_row,
                bg=COLORS["panel_light"],
                fg=COLORS["text"],
                insertbackground=COLORS["text"],
                relief="flat",
                font=("Courier", 10),
            )
            add_entry.grid(row=0, column=0, sticky="ew", ipady=6)
            tk.Button(
                add_row,
                text="Add",
                command=lambda: self._add_checklist_screen_item(add_entry),
                bg=COLORS["accent"],
                fg=COLORS["background"],
                activebackground=COLORS["text"],
                activeforeground=COLORS["background"],
                bd=0,
                padx=12,
                pady=5,
                font=("Courier", 9, "bold"),
                cursor="hand2",
            ).grid(row=0, column=1, padx=(6, 0))
            add_entry.bind(
                "<Return>",
                lambda _event: self._add_checklist_screen_item(add_entry),
            )
            self.checklist_add_entry = add_entry

            list_frame = tk.Frame(screen, bg=COLORS["background"])
            list_frame.grid(row=3, column=0, sticky="nsew")
            list_frame.columnconfigure(0, weight=1)
            list_frame.rowconfigure(0, weight=1)
            canvas = tk.Canvas(
                list_frame,
                bg=COLORS["background"],
                highlightthickness=0,
            )
            scrollbar = tk.Scrollbar(
                list_frame,
                orient="vertical",
                command=canvas.yview,
                width=12,
                bg=COLORS["panel"],
                troughcolor=COLORS["panel_light"],
                activebackground=COLORS["accent"],
                highlightthickness=0,
                bd=0,
            )
            canvas.configure(yscrollcommand=scrollbar.set)
            canvas.grid(row=0, column=0, sticky="nsew")
            scrollbar.grid(row=0, column=1, sticky="ns")
            content = tk.Frame(canvas, bg=COLORS["background"])
            content_window = canvas.create_window(
                (0, 0), window=content, anchor="nw"
            )
            content.bind(
                "<Configure>",
                lambda _event: canvas.configure(scrollregion=canvas.bbox("all")),
            )
            canvas.bind(
                "<Configure>",
                lambda event: canvas.itemconfigure(content_window, width=event.width),
            )
            self.checklist_screen_content = content

            buttons = tk.Frame(screen, bg=COLORS["background"])
            buttons.grid(row=4, column=0, sticky="e", pady=(8, 0))
            tk.Button(
                buttons,
                text="Clear All",
                command=self._clear_checklist,
                bg=COLORS["panel_light"],
                fg=COLORS["text"],
                activebackground=COLORS["user_bubble"],
                activeforeground=COLORS["text"],
                bd=0,
                padx=10,
                pady=5,
                font=("Courier", 9),
                cursor="hand2",
            ).pack(side="right")

        self.checklist_screen_frame.grid(
            row=2, column=0, sticky="nsew", padx=10, pady=(0, 8)
        )
        self.checklist_screen_frame.rowconfigure(3, weight=1)
        self._refresh_checklist_screen()
        self.checklist_add_entry.focus_set()
        self.chat_window.lift()

    def _refresh_checklist_screen(self):
        content = getattr(self, "checklist_screen_content", None)
        if content is None or not content.winfo_exists():
            return
        for child in content.winfo_children():
            child.destroy()

        try:
            items = self._read_checklist()
        except (OSError, json.JSONDecodeError, ValueError) as error:
            tk.Label(
                content,
                text=f"Couldn't read checklist: {error}",
                bg=COLORS["background"],
                fg="orange",
                font=("Courier", 9),
            ).pack(anchor="w")
            return

        self.checklist_item_entries = []
        if not items:
            tk.Label(
                content,
                text="No checklist items yet.",
                bg=COLORS["background"],
                fg=COLORS["muted"],
                font=("Courier", 9),
            ).pack(anchor="w")
            return

        for index, item in enumerate(items):
            row = tk.Frame(content, bg=COLORS["panel"], padx=8, pady=5)
            row.pack(fill="x", pady=3)
            row.columnconfigure(1, weight=1)

            tk.Button(
                row,
                text="Complete",
                command=lambda i=index: self._complete_checklist_screen_item(i),
                bg=COLORS["panel"],
                fg=COLORS["accent"],
                activebackground=COLORS["panel_light"],
                activeforeground=COLORS["text"],
                bd=0,
                padx=8,
                pady=4,
                font=("Courier", 8, "bold"),
                cursor="hand2",
            ).grid(row=0, column=0, padx=(0, 6))

            entry = tk.Entry(
                row,
                bg=COLORS["panel"],
                fg=COLORS["text"],
                insertbackground=COLORS["text"],
                relief="flat",
                font=("Courier", 9),
            )
            entry.insert(0, item)
            entry.grid(row=0, column=1, sticky="ew", ipady=4)
            entry.bind("<KeyRelease>", lambda _event: self._save_checklist_screen())
            self.checklist_item_entries.append(entry)

    def _add_checklist_screen_item(self, add_entry):
        item = add_entry.get().strip()
        if not item:
            return
        try:
            items = self._read_checklist()
            items.append(item)
            self._save_checklist(items)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't update checklist",
                str(error),
                parent=self.chat_window,
            )
            return
        add_entry.delete(0, "end")
        self._refresh_checklist_screen()

    def _save_checklist_screen(self):
        entries = getattr(self, "checklist_item_entries", [])
        items = [
            entry.get().strip()
            for entry in entries
            if entry.winfo_exists() and entry.get().strip()
        ]
        try:
            self._save_checklist(items)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't save checklist",
                str(error),
                parent=self.chat_window,
            )

    def _complete_checklist_screen_item(self, index):
        try:
            items = self._read_checklist()
            if 0 <= index < len(items):
                items.pop(index)
                self._save_checklist(items)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't complete checklist item",
                str(error),
                parent=self.chat_window,
            )
            return
        self._refresh_checklist_screen()

    def _clear_checklist(self):
        if not messagebox.askyesno(
            "Clear checklist",
            "Clear every checklist item?",
            parent=self.chat_window,
        ):
            return
        try:
            self._save_checklist([])
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't clear checklist",
                str(error),
                parent=self.chat_window,
            )
            return
        self._refresh_checklist_screen()

    def _refresh_tools_screen(self):
        content = getattr(self, "tools_screen_content", None)
        if content is None or not content.winfo_exists():
            return
        for child in content.winfo_children():
            child.destroy()

        tk.Label(
            content,
            text="BUILT-IN",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Courier", 9, "bold"),
        ).pack(anchor="w", pady=(0, 5))
        for label, command in (
            ("Search files", "search"),
            ("Search the web", "search web"),
            ("Open browser", "open browser"),
            ("Calculator", "open calculator"),
            ("Notepad", "open notepad"),
            ("Checklist", "open checklist"),
            ("File Explorer", "open file explorer"),
            ("Paint", "open paint"),
        ):
            self._add_tool_card(content, label, command, can_remove=False)

        tk.Label(
            content,
            text="MY TOOLS",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Courier", 9, "bold"),
        ).pack(anchor="w", pady=(12, 5))
        try:
            custom_tools = self._read_custom_tools()
        except (OSError, json.JSONDecodeError, ValueError) as error:
            tk.Label(
                content,
                text=f"Couldn't load tools: {error}",
                bg=COLORS["background"],
                fg="orange",
                font=("Courier", 9),
            ).pack(anchor="w")
            return
        if not custom_tools:
            tk.Label(
                content,
                text="No added tools yet.",
                bg=COLORS["background"],
                fg=COLORS["muted"],
                font=("Courier", 9),
            ).pack(anchor="w")
            return
        for tool in custom_tools:
            self._add_tool_card(
                content,
                tool["name"],
                tool["path"],
                can_remove=True,
                custom=True,
            )

    def _add_tool_card(self, parent, label, command, can_remove=False, custom=False):
        card = tk.Frame(parent, bg=COLORS["panel"], padx=8, pady=7)
        card.pack(fill="x", pady=3)
        tk.Button(
            card,
            text=label,
            command=(lambda p=command: self._run_custom_tool_card(p)) if custom
            else (lambda c=command: self._run_tools_action(c)),
            bg=COLORS["panel"],
            fg=COLORS["text"],
            activebackground=COLORS["panel_light"],
            activeforeground=COLORS["accent"],
            anchor="w",
            bd=0,
            pady=5,
            font=("Courier", 9, "bold"),
            cursor="hand2",
        ).pack(side="left", fill="x", expand=True)
        if can_remove:
            tk.Button(
                card,
                text="Remove",
                command=lambda p=command: self._remove_custom_tool(p),
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                activebackground=COLORS["user_bubble"],
                activeforeground=COLORS["text"],
                bd=0,
                padx=8,
                font=("Courier", 8),
                cursor="hand2",
            ).pack(side="right")

    def _run_tools_action(self, action):
        if action == "search":
            self._prompt_search()
        elif action == "search web":
            self._prompt_web_search()
        elif action == "open checklist":
            self._open_checklist_screen()
        else:
            self._submit_text(action)

    def _browse_custom_tool(self):
        path = filedialog.askopenfilename(
            title="Add a program or file",
            parent=self.chat_window or self.root,
        )
        if path:
            self._register_custom_tool(Path(path))

    def _on_tool_drop(self, event):
        data = str(event.data).strip()
        try:
            paths = list(self.root.tk.splitlist(data))
        except tk.TclError:
            paths = [data]
        if not paths:
            return "break"
        for raw_path in paths:
            path_text = raw_path.strip().strip("{}").strip('"').strip()
            if path_text:
                self._register_custom_tool(Path(path_text))
        return "break"

    def _read_custom_tools(self):
        if not CUSTOM_TOOLS_FILE.exists():
            return []
        tools = json.loads(CUSTOM_TOOLS_FILE.read_text(encoding="utf-8"))
        if not isinstance(tools, list) or not all(
            isinstance(tool, dict)
            and isinstance(tool.get("name"), str)
            and isinstance(tool.get("path"), str)
            for tool in tools
        ):
            raise ValueError("the tools file does not contain valid tool entries")
        return tools

    def _save_custom_tools(self, tools):
        CUSTOM_TOOLS_FILE.write_text(
            json.dumps(tools, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _register_custom_tool(self, path):
        path = path.expanduser()
        if not path.exists():
            messagebox.showerror(
                "Tool not found",
                f"Edgar couldn't find:\n{path}",
                parent=self.chat_window or self.root,
            )
            return
        try:
            tools = self._read_custom_tools()
            key = os.path.normcase(os.path.abspath(os.fspath(path)))
            tools = [
                tool for tool in tools
                if os.path.normcase(os.path.abspath(tool["path"])) != key
            ]
            tools.append({"name": path.stem or path.name, "path": str(path)})
            self._save_custom_tools(tools)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't add tool",
                str(error),
                parent=self.chat_window or self.root,
            )
            return
        self._refresh_tools_screen()
        self._show_menu_response(f"Added “{path.stem or path.name}” to your tools.", "happy")

    def _run_custom_tool_card(self, path):
        message, mood = self._launch_custom_tool(path)
        self._show_menu_response(message, mood)

    def _remove_custom_tool(self, path):
        try:
            tools = self._read_custom_tools()
            tools = [
                tool for tool in tools
                if os.path.normcase(os.path.abspath(tool["path"]))
                != os.path.normcase(os.path.abspath(path))
            ]
            self._save_custom_tools(tools)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            messagebox.showerror(
                "Couldn't remove tool",
                str(error),
                parent=self.chat_window or self.root,
            )
            return
        self._refresh_tools_screen()
        self._show_menu_response("Removed the tool.", "curious")

    def _launch_custom_tool(self, path_text):
        path = Path(path_text).expanduser()
        if not path.exists():
            return ("That tool no longer exists. Remove it and add it again.", "confused")
        try:
            if path.suffix.casefold() == ".py" and os.name == "nt":
                executable = sys.executable
                windowless = Path(executable).with_name("pythonw.exe")
                if windowless.is_file():
                    executable = str(windowless)
                subprocess.Popen([executable, str(path)], cwd=str(path.parent), creationflags=subprocess.CREATE_NO_WINDOW)
            elif os.name == "nt":
                os.startfile(str(path))
            else:
                subprocess.Popen([str(path)], cwd=str(path.parent))
        except (OSError, subprocess.SubprocessError) as error:
            return (f"I couldn't launch “{path.name}”: {error}", "confused")
        return (f"Started “{path.stem or path.name}”.", "happy")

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

    def _prompt_delete_note(self):
        try:
            notes = self._read_notes()
        except (OSError, json.JSONDecodeError, ValueError) as error:
            self._show_menu_response(
                f"I couldn't read your notes: {error}", "confused"
            )
            return
        if not notes:
            self._show_menu_response("There are no notes to delete.", "curious")
            return

        choices = "\n".join(
            f"{index + 1}. {note}" for index, note in enumerate(notes)
        )
        selected = simpledialog.askinteger(
            "Delete note",
            f"Choose the number of the note to delete:\n{choices}",
            minvalue=1,
            maxvalue=len(notes),
            parent=self.chat_window or self.root,
        )
        if selected is None:
            return
        deleted = notes.pop(selected - 1)
        try:
            self._save_notes(notes)
        except (OSError, json.JSONDecodeError, ValueError) as error:
            self._show_menu_response(
                f"I couldn't delete that note: {error}", "confused"
            )
            return
        self._show_menu_response(
            f"Deleted “{deleted}” from your notes.", "happy"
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
        self._show_menu_response(
            f"Completed “{completed}”.", "happy"
        )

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
            bubble = tk.Frame(
                row,
                bg=COLORS["assistant_bubble"],
                relief="solid",
                bd=1,
                highlightthickness=1,
                highlightbackground=COLORS["text"],
            )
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
            padx=12,
            pady=9,
            font=("Courier", 10),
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

    # Local assistant and note storage
    def _on_return(self, _event):
        self._submit_text()
        return "break"

    @staticmethod
    def _desktop_directories():
        candidates = [Path.home() / "Desktop"]
        errors = []
        if os.name == "nt":
            shell32 = ctypes.windll.shell32
            for csidl, label in (
                (0x0010, "user Desktop"),
                (0x0019, "public Desktop"),
            ):
                folder = ctypes.create_unicode_buffer(260)
                try:
                    result = shell32.SHGetFolderPathW(
                        None, csidl, None, 0, folder
                    )
                except (AttributeError, OSError, ctypes.ArgumentError) as error:
                    errors.append(f"Couldn't locate the {label}: {error}")
                else:
                    if result == 0 and folder.value:
                        candidates.append(Path(folder.value))
                    elif result != 0:
                        errors.append(
                            f"Windows couldn't locate the {label} "
                            f"(error {result})."
                        )

            for variable in ("OneDrive", "OneDriveCommercial", "OneDriveConsumer"):
                one_drive = os.environ.get(variable)
                if one_drive:
                    candidates.append(Path(one_drive) / "Desktop")
            public_directory = os.environ.get("PUBLIC")
            if public_directory:
                candidates.append(Path(public_directory) / "Desktop")

        directories = []
        seen = set()
        for candidate in candidates:
            try:
                candidate_stat = candidate.stat()
            except FileNotFoundError:
                continue
            except OSError as error:
                errors.append(f"Couldn't check '{candidate}': {error}")
                continue
            if not stat.S_ISDIR(candidate_stat.st_mode):
                continue
            key = os.path.normcase(os.path.abspath(os.fspath(candidate)))
            if key not in seen:
                directories.append(candidate)
                seen.add(key)
        return directories, errors

    def _find_desktop_matches(self, requested_name):
        requested_path = Path(requested_name)
        if requested_path.is_absolute() or requested_path.name != requested_name:
            return [], []

        requested_key = requested_path.name.casefold()
        directories, errors = self._desktop_directories()
        matches = []
        for directory in directories:
            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        try:
                            if not (entry.is_file() or entry.is_dir()):
                                continue
                        except OSError as error:
                            errors.append(f"Couldn't check '{entry.path}': {error}")
                            continue
                        item = Path(entry.path)
                        if (
                            entry.name.casefold() == requested_key
                            or item.stem.casefold() == requested_key
                        ):
                            matches.append(item)
            except OSError as error:
                errors.append(f"Couldn't search '{directory}': {error}")

        exact_matches = [
            item for item in matches if item.name.casefold() == requested_key
        ]
        if exact_matches:
            matches = exact_matches
        unique_matches = {
            os.path.normcase(os.path.abspath(os.fspath(item))): item
            for item in matches
        }
        return sorted(
            unique_matches.values(),
            key=lambda item: (item.name.casefold(), str(item).casefold()),
        ), errors

    def _submit_text(self, text=None):
        entry = self.message_entry
        if text is None:
            if entry is None:
                return
            text = entry.get()
        text = text.strip()
        if not text:
            return
        if entry is not None:
            entry.delete(0, "end")
        self._add_message(text, is_user=True)
        window_response = self._respond_to_window_command(text)
        if window_response is not None:
            self._add_message(window_response[0], is_user=False)
            self._set_bubble(window_response[0])
            self._react(window_response[1])
            return
        web_query = self._parse_web_search_command(text)
        if web_query is not None:
            if not web_query:
                reply = "What should I search for? I haven't mastered guessing yet."
                self._add_message(reply, is_user=False)
                self._set_bubble(reply)
                self._react("curious")
            else:
                reply, mood = self._search_web(web_query)
                self._add_message(reply, is_user=False)
                self._set_bubble(reply)
                self._react(mood)
            return
        search_request = self._parse_search_command(text)
        if search_request is not None:
            query, roots = search_request
            if not query:
                reply = (
                    "What file should I look for? Try “search report”; "
                    "crystal balls aren't indexed."
                )
                self._add_message(reply, is_user=False)
                if not self.search_in_progress:
                    self._set_bubble(reply)
                    self._react("curious")
            elif self.search_in_progress:
                self._add_message(
                    "I'm still searching. One mystery at a time, please.",
                    is_user=False,
                )
            else:
                self._start_file_search(query, roots)
            return

        application_response = self._respond_to_application_command(text)
        if application_response is not None:
            self._add_message(application_response[0], is_user=False)
            self._set_bubble(application_response[0])
            self._react(application_response[1])
            return

        open_match = re.match(r"^\s*open\s+(.+?)\s*$", text, re.IGNORECASE)
        if open_match is not None:
            requested_path = open_match.group(1).strip().strip('"')
            path = Path(requested_path).expanduser()
            if not path.is_absolute() and path.name == requested_path:
                desktop_matches, desktop_errors = self._find_desktop_matches(
                    requested_path
                )
                if len(desktop_matches) == 1:
                    reply, mood = self._open_file_path(desktop_matches[0])
                    self._add_message(reply, is_user=False)
                    self._set_bubble(reply)
                    self._react(mood)
                    return
                if len(desktop_matches) > 1:
                    matching_names = ", ".join(
                        f"“{item.name}”" for item in desktop_matches
                    )
                    reply = (
                        f"I found several Desktop matches for “{requested_path}”: "
                        f"{matching_names}. Which one did you mean? I'm not "
                        "choosing at random."
                    )
                    self._add_message(reply, is_user=False)
                    self._set_bubble(reply)
                    self._react("confused")
                    return
                if desktop_errors:
                    self._add_message(
                        "I couldn't check the Desktop ("
                        + "; ".join(desktop_errors)
                        + "). I'll search elsewhere.",
                        is_user=False,
                    )
            if (
                not path.is_absolute()
                and path.name == requested_path
                and not (APP_DIR / path).is_file()
                and not (Path.home() / path).is_file()
            ):
                if self.search_in_progress:
                    self._add_message(
                        "I'm still searching. One mystery at a time, please.",
                        is_user=False,
                    )
                else:
                    self._start_file_search(
                        requested_path,
                        roots=None,
                        exact_name=True,
                        open_requested=True,
                    )
                return

        reply, mood = self._respond(text)
        self._add_message(reply, is_user=False)
        if not self.search_in_progress:
            if self._normalize_text(text) not in HELP_COMMANDS:
                self._set_bubble(reply)
            self._react(mood)

    def _read_notes(self):
        if not NOTES_FILE.exists():
            return []
        notes = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
        if not isinstance(notes, list) or not all(
            isinstance(note, str) for note in notes
        ):
            raise ValueError("the notes file does not contain a list of text notes")
        return notes

    def _save_notes(self, notes):
        NOTES_FILE.write_text(
            json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _read_checklist(self):
        if not CHECKLIST_FILE.exists():
            return []
        items = json.loads(CHECKLIST_FILE.read_text(encoding="utf-8"))
        if not isinstance(items, list) or not all(
            isinstance(item, str) for item in items
        ):
            raise ValueError(
                "the checklist file does not contain a list of text items"
            )
        return items

    def _save_checklist(self, items):
        CHECKLIST_FILE.write_text(
            json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    @staticmethod
    def _parse_web_search_command(text):
        stripped = text.strip()
        for prefix in WEB_SEARCH_PREFIXES:
            match = re.match(
                rf"^(?:please\s+|edgar\s+)?{prefix}\b(?:\s+(.*?))?\s*[.!?]*$",
                stripped,
                re.IGNORECASE,
            )
            if match is not None:
                return (match.group(1) or "").strip()
        return None

    @staticmethod
    def _parse_search_command(text):
        match = re.match(
            r"^\s*search(?:\s+for)?(?:\s+(.+?))?\s*$", text, re.IGNORECASE
        )
        if match is None:
            return None

        query = (match.group(1) or "").strip()
        roots = None
        folder_match = re.match(r"^(.*?)\s+in\s+(.+)$", query, re.IGNORECASE)
        if folder_match is not None:
            folder_text = folder_match.group(2).strip().strip('"')
            folder = Path(folder_text).expanduser()
            if folder.is_absolute() or "\\" in folder_text or "/" in folder_text:
                query = folder_match.group(1).strip()
                if not folder.is_absolute():
                    folder = Path.home() / folder
                roots = [folder]
        return query, roots

    @staticmethod
    def _search_web(query):
        search_url = (
            "https://www.google.com/search?q="
            + urllib.parse.quote_plus(query)
        )
        try:
            opened = webbrowser.open(search_url, new=2)
        except (OSError, webbrowser.Error) as error:
            return (
                f"I couldn't open your default browser: {error}. It seems "
                "reluctant.",
                "confused",
            )
        if not opened:
            return (
                "I couldn't open a browser window. Check your default browser "
                "settings and try again; it may need a nudge.",
                "confused",
            )
        return (
            f"I've opened Google results for “{query}” in your default browser. "
            "Google Chrome, if that's what you chose.",
            "happy",
        )

    @staticmethod
    def _available_search_roots():
        if os.name != "nt":
            return [Path("/")], []

        try:
            drive_mask = ctypes.windll.kernel32.GetLogicalDrives()
        except (AttributeError, OSError) as error:
            return [Path.home()], [f"Couldn't list available drives: {error}"]

        roots = [
            Path(f"{chr(ord('A') + index)}:\\")
            for index in range(26)
            if drive_mask & (1 << index)
        ]
        if not roots:
            return [Path.home()], ["Windows did not report any available drives."]
        return roots, []

    def _run_file_search(
        self,
        query,
        roots,
        exact_name,
        open_requested,
        generation,
        after_id,
        result_queue,
    ):
        root = roots[0] if roots else None
        matches, next_after_id, has_more, indexing, errors = self.file_index.search(
            query,
            exact_name=exact_name,
            root=root,
            after_id=after_id,
        )
        result_queue.put(
            (
                generation,
                query,
                matches,
                next_after_id,
                has_more,
                errors,
                open_requested,
                indexing,
            )
        )

    def _start_file_search(
        self, query, roots, exact_name=False, open_requested=False
    ):
        self.search_generation += 1
        generation = self.search_generation
        if self.search_index_job is not None:
            self.root.after_cancel(self.search_index_job)
            self.search_index_job = None
        self.active_search = {
            "generation": generation,
            "query": query,
            "roots": roots,
            "exact_name": exact_name,
            "open_requested": open_requested,
            "cursor": 0,
            "has_more": False,
            "indexing": True,
            "page_in_progress": False,
            "paths": [],
            "seen_paths": set(),
            "announced_results": False,
            "errors": [],
            "heading_label": None,
            "status_label": None,
            "results_widget": None,
            "load_button": None,
            "bubble": None,
            "error_button": None,
            "error_details": None,
            "error_updater": None,
        }
        self.search_in_progress = True
        self.search_phase = 0
        self._cancel_behavior()
        self._stop_travel()
        self._play_animation("think", loop=True)
        self._set_bubble("Looking now. This may take a moment.")
        self.search_progress_job = self.root.after(
            450, self._update_search_progress
        )

        worker = threading.Thread(
            target=self._run_file_search,
            args=(
                query,
                roots,
                exact_name,
                open_requested,
                generation,
                0,
                self.search_queue,
            ),
            name="EdgarFileSearch",
            daemon=True,
        )
        try:
            worker.start()
        except RuntimeError as error:
            self.search_queue.put(
                (
                    generation,
                    query,
                    [],
                    0,
                    False,
                    [f"Search couldn't be started: {error}"],
                    open_requested,
                    self.file_index.status()[0],
                )
            )

    def _update_search_progress(self):
        if not self.search_in_progress:
            self.search_progress_job = None
            return

        self.search_phase = self.search_phase % 3 + 1
        self._set_bubble("Still looking" + "." * self.search_phase)
        try:
            result = self.search_queue.get_nowait()
        except queue.Empty:
            self.search_progress_job = self.root.after(
                450, self._update_search_progress
            )
            return

        if result[0] != self.search_generation:
            self.search_progress_job = self.root.after(
                100, self._update_search_progress
            )
            return

        self.search_in_progress = False
        self.search_progress_job = None
        self._finish_file_search(result, initial=True)

    def _finish_file_search(self, result, initial=False):
        (
            generation,
            query,
            rows,
            next_after_id,
            has_more,
            errors,
            open_requested,
            indexing,
        ) = result
        context = self.active_search
        if context is None or generation != self.search_generation:
            return

        context["page_in_progress"] = False
        page_paths = [path for _row_id, path in rows]
        if (
            open_requested
            and not indexing
            and not has_more
            and len(context["paths"]) + len(page_paths) == 1
        ):
            path = page_paths[0] if page_paths else context["paths"][0]
            self.active_search = None
            reply, mood = self._open_file_path(Path(path))
            self._add_message(reply, is_user=False)
            self._set_bubble(
                "I found it. How unusual." if mood == "happy" else reply
            )
            self._react(mood)
            return

        context["cursor"] = next_after_id
        context["has_more"] = has_more
        context["indexing"] = indexing
        for error in errors:
            if error not in context["errors"]:
                context["errors"].append(error)

        if context["heading_label"] is None:
            if not page_paths and not indexing and not context["errors"]:
                self.active_search = None
                self._add_message(
                    self._format_search_results(query, []),
                    is_user=False,
                )
                if initial:
                    self._set_bubble("No matches. They may be hiding.")
                    self._react("curious")
                return
            self._add_file_search_results(context)

        self._append_search_paths(context, rows)
        self._update_search_result_status(context)

        if initial:
            if context["paths"]:
                context["announced_results"] = True
                self._set_bubble("I found some results. How unusual.")
                self._react("happy")
            elif indexing:
                self._set_bubble("Still looking. This may take a moment.")
                self._play_animation("think", loop=True)
            elif context["errors"]:
                self._set_bubble(
                    "I finished searching; some places were off-limits."
                )
                self._react("confused")
        elif context["paths"] and not context["announced_results"]:
            context["announced_results"] = True
            self._set_bubble("I found some results. How unusual.")
            self._react("happy")
        elif not indexing and not context["paths"]:
            if context["errors"]:
                self._set_bubble(
                    "I finished searching; some places were off-limits."
                )
                self._react("confused")
            else:
                self._set_bubble("No matches. They may be hiding.")
                self._react("curious")
        if indexing and not has_more:
            self._schedule_search_index_check()

    def _start_search_page(self, context):
        if (
            context is not self.active_search
            or context["page_in_progress"]
        ):
            return
        context["page_in_progress"] = True
        self._update_search_result_status(context)
        worker = threading.Thread(
            target=self._run_file_search,
            args=(
                context["query"],
                context["roots"],
                context["exact_name"],
                context["open_requested"],
                context["generation"],
                context["cursor"],
                self.search_page_queue,
            ),
            name="EdgarFileSearchPage",
            daemon=True,
        )
        try:
            worker.start()
        except RuntimeError as error:
            self.search_page_queue.put(
                (
                    context["generation"],
                    context["query"],
                    [],
                    context["cursor"],
                    False,
                    [f"Search couldn't be started: {error}"],
                    context["open_requested"],
                    self.file_index.status()[0],
                )
            )
        if self.search_page_job is None:
            self.search_page_job = self.root.after(
                100, self._poll_search_page
            )

    def _load_more_search_results(self, context):
        self._start_search_page(context)

    def _poll_search_page(self):
        try:
            result = self.search_page_queue.get_nowait()
        except queue.Empty:
            self.search_page_job = self.root.after(
                100, self._poll_search_page
            )
            return
        self.search_page_job = None
        if result[0] == self.search_generation:
            self._finish_file_search(result)
        context = self.active_search
        if context is not None and context["page_in_progress"]:
            self.search_page_job = self.root.after(
                100, self._poll_search_page
            )

    def _schedule_search_index_check(self):
        if self.search_index_job is None and self.active_search is not None:
            self.search_index_job = self.root.after(
                500, self._check_search_index
            )

    def _check_search_index(self):
        self.search_index_job = None
        context = self.active_search
        if context is None:
            return

        indexing, current_errors = self.file_index.status()
        for error in current_errors:
            if error not in context["errors"]:
                context["errors"].append(error)
        context["indexing"] = indexing
        if (
            not context["page_in_progress"]
            and not context["has_more"]
            and self.file_index.index_changed.is_set()
        ):
            self.file_index.index_changed.clear()
            self._start_search_page(context)
            return

        self._update_search_result_status(context)
        if indexing and not context["has_more"]:
            self._schedule_search_index_check()

    def _append_search_paths(self, context, rows):
        new_paths = []
        for _row_id, path in rows:
            if path not in context["seen_paths"]:
                context["seen_paths"].add(path)
                new_paths.append(path)
        if not new_paths or context["results_widget"] is None:
            return

        results = context["results_widget"]
        previous_count = len(context["paths"])
        was_at_bottom = (
            previous_count > 0 and results.yview()[1] >= 0.999
        )
        selection = results.tag_ranges("sel")
        if previous_count:
            results.insert("end-1c", "\n" + "\n".join(new_paths))
        else:
            results.insert("1.0", "\n".join(new_paths))
        start_line = previous_count + 1
        end_line = previous_count + len(new_paths)
        results.tag_add(
            "file_path", f"{start_line}.0", f"{end_line}.end"
        )
        if selection:
            results.tag_add("sel", *selection)
        if was_at_bottom:
            results.yview_moveto(1)
        context["paths"].extend(new_paths)

    def _add_file_search_results(self, context):
        if (
            self.messages_frame is None
            or self.chat_window is None
            or not self.chat_window.winfo_exists()
        ):
            return

        row = tk.Frame(self.messages_frame, bg=COLORS["background"])
        row.pack(fill="x", padx=8, pady=4)
        bubble = tk.Frame(row, bg=COLORS["assistant_bubble"])
        bubble.pack(side="left", anchor="w")
        context["bubble"] = bubble
        context["heading_label"] = tk.Label(
            bubble,
            text="",
            justify="left",
            anchor="w",
            wraplength=275,
            bg=COLORS["assistant_bubble"],
            fg=COLORS["text"],
            padx=11,
            pady=4,
            font=("Courier", 9),
        )
        context["heading_label"].pack(fill="x")
        context["results_widget"] = self._add_search_result_list(
            bubble, context
        )
        context["status_label"] = tk.Label(
            bubble,
            text="",
            justify="left",
            anchor="w",
            wraplength=275,
            bg=COLORS["assistant_bubble"],
            fg=COLORS["text"],
            padx=11,
            pady=4,
            font=("Courier", 9),
        )
        context["status_label"].pack(fill="x")
        context["load_button"] = tk.Button(
            bubble,
            text="Load more results",
            command=lambda: self._load_more_search_results(context),
            bg=COLORS["panel_light"],
            fg=COLORS["text"],
            activebackground=COLORS["user_bubble"],
            activeforeground=COLORS["text"],
            bd=0,
            padx=8,
            pady=4,
            font=("Courier", 8),
            cursor="hand2",
        )
        if context["errors"]:
            (
                context["error_button"],
                context["error_details"],
                context["error_updater"],
            ) = self._add_access_error_list(bubble, context["errors"])
        self._bind_chat_scroll(row)
        self._update_search_result_status(context)

    def _update_search_result_status(self, context):
        if context.get("heading_label") is None:
            return
        result_count = len(context["paths"])
        if result_count:
            count_text = f"{result_count}{'+' if context['has_more'] or context['indexing'] else ''}"
            heading = f"{count_text} result(s) for “{context['query']}”"
        elif context["indexing"]:
            heading = f"Searching for “{context['query']}”…"
        else:
            heading = f"No matches for “{context['query']}”."
        context["heading_label"].configure(text=heading)
        if context["has_more"]:
            status = "More results are available; load the next page."
        elif context["indexing"]:
            status = "Scanning continues; new matches update automatically."
        else:
            status = "Search complete."
        context["status_label"].configure(
            text=(
                f"{status} Double-click a result to open it; "
                "select text to copy."
            )
        )
        if context["errors"] and context["bubble"] is not None:
            if context["error_button"] is None:
                (
                    context["error_button"],
                    context["error_details"],
                    context["error_updater"],
                ) = self._add_access_error_list(
                    context["bubble"], context["errors"]
                )
            else:
                expanded = bool(context["error_details"].winfo_manager())
                if expanded:
                    context["error_updater"]()
                arrow = "▾" if expanded else "▸"
                context["error_button"].configure(
                    text=f"Access errors ({len(context['errors'])})  {arrow}"
                )
        load_button = context["load_button"]
        if context["has_more"]:
            if not load_button.winfo_manager():
                load_button.pack(fill="x", padx=8, pady=(0, 4))
            load_button.configure(
                state="disabled" if context["page_in_progress"] else "normal",
                text=(
                    "Loading results..."
                    if context["page_in_progress"]
                    else "Load more results"
                ),
            )
        elif load_button.winfo_manager():
            load_button.pack_forget()

    @staticmethod
    def _format_search_results(query, errors):
        reply = (
            f"I couldn't find any matches for “{query}”. They may be hiding; "
            "I'll leave the investigation to you."
        )
        if errors:
            reply += ACCESS_ERRORS_MARKER + "\n".join(errors)
        return reply

    def _open_file_path(self, path):
        try:
            os.startfile(str(path))
        except OSError as error:
            return (
                f"I couldn't open “{path}”: {error}. It has declined to "
                "cooperate.",
                "confused",
            )
        return (f"I'm opening {path}. Try not to lose it.", "happy")

    def _open_file_link(self, path):
        reply, mood = self._open_file_path(path)
        self._add_message(reply, is_user=False)
        self._set_bubble(reply)
        self._react(mood)

    def _respond_to_files(self, text):
        open_match = re.match(r"^\s*open\s+(.+?)\s*$", text, re.IGNORECASE)
        if open_match is None:
            return None

        requested_path = open_match.group(1).strip().strip('"')
        path = Path(requested_path).expanduser()
        if not path.is_absolute():
            candidates = (APP_DIR / path, Path.home() / path)
            path = next((candidate for candidate in candidates if candidate.is_file()), path)
        if not path.is_file():
            return (
                f"I couldn't find “{requested_path}”. Try searching for it and "
                "opening a result. The filesystem is being unhelpful.",
                "confused",
            )
        return self._open_file_path(path)

    def _respond_to_application_command(self, text):
        command = self._normalize_text(text)
        command = re.sub(
            r"^(?:(?:please|edgar|can you|could you)\s+)+", "", command
        )
        match = re.match(r"^(?:open|launch|start)\s+(.+)$", command)
        if match is None:
            return None

        application = match.group(1).strip()
        executable = APPLICATION_COMMANDS.get(application)
        if executable is None:
            try:
                custom_tools = self._read_custom_tools()
            except (OSError, json.JSONDecodeError, ValueError):
                custom_tools = []
            requested = application.casefold()
            for tool in custom_tools:
                if (
                    tool["name"].casefold() == requested
                    or Path(tool["path"]).stem.casefold() == requested
                ):
                    return self._launch_custom_tool(tool["path"])
            return None
        if executable.startswith("https://"):
            try:
                opened = webbrowser.open(executable, new=2)
            except (OSError, webbrowser.Error) as error:
                return (
                    f"I couldn't open your default browser: {error}. It seems "
                    "reluctant.",
                    "confused",
                )
            if not opened:
                return (
                    "I couldn't open a browser window. Check your default browser "
                    "settings and try again; it may need a nudge.",
                    "confused",
                )
            return ("I've opened your default browser. Do try to stay on task.", "happy")
        if os.name != "nt":
            return (
                "Those application shortcuts only work on Windows. I can't "
                "launch that one here, however much we'd like to.",
                "confused",
            )
        try:
            os.startfile(executable)
        except OSError as error:
            return (f"I couldn't open {application}: {error}", "confused")
        return (f"I've opened {application}. Try not to get distracted.", "happy")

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
            self._open_notes_screen()
            try:
                notes = self._read_notes()
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't read your notes: {error}", "confused")
            if not notes:
                return (
                    "I opened the notepad. You don't have any saved notes yet.",
                    "curious",
                )
            return (
                "I opened your notes in the notepad.",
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
                items[item_index] = new_item.strip('"\'')
                self._save_checklist(items)
            except (OSError, json.JSONDecodeError, ValueError) as error:
                return (f"I couldn't update your checklist: {error}", "confused")
            cleaned_new_item = new_item.strip('"\'')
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

    # Application shutdown
    def close(self):
        self.search_in_progress = False
        self.search_generation += 1
        self.active_search = None
        for attribute in (
            "idle_text_job",
            "search_progress_job",
            "search_page_job",
            "search_index_job",
        ):
            job = getattr(self, attribute)
            if job is not None:
                self.root.after_cancel(job)
                setattr(self, attribute, None)
        self._cancel_behavior()
        self._stop_travel()
        if self.animation_job is not None:
            self.root.after_cancel(self.animation_job)
        for timer_job in self.timer_jobs:
            self.root.after_cancel(timer_job)
        self.timer_jobs.clear()
        for reminder_job in self.reminder_jobs:
            self.root.after_cancel(reminder_job)
        self.reminder_jobs.clear()
        self.file_index.close()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
