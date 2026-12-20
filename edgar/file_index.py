# Background File Indexing and Filesystem monitoring

from .dependencies import *
from .settings import *

class FileIndexEventHandler(FileSystemEventHandler):
    def __init__(self, events):
        super().__init__()
        self.events = events

    def on_created(self, event):
        self.events.put(
            ("scan" if event.is_directory else "upsert", event.src_path)
        )

    def on_modified(self, event):
        if not event.is_directory:
            self.events.put(("upsert", event.src_path))

    def on_deleted(self, event):
        self.events.put(
            ("delete_tree" if event.is_directory else "delete", event.src_path)
        )

    def on_moved(self, event):
        self.events.put(
            ("delete_tree" if event.is_directory else "delete", event.src_path)
        )
        self.events.put(
            ("scan" if event.is_directory else "upsert", event.dest_path)
        )

class FileIndexService:
    def __init__(self, database_path):
        self.database_path = Path(database_path)
        self.roots = []
        self.events = queue.Queue()
        self.stop_event = threading.Event()
        self.index_ready = threading.Event()
        self.index_changed = threading.Event()
        self.errors = []
        self.error_set = set()
        self.errors_lock = threading.Lock()
        self.status_lock = threading.Lock()
        self.indexing = True
        self.observer = None
        self.worker = None
        self.initialization_error = None
        self.ignored_paths = {
            os.path.normcase(os.path.abspath(str(self.database_path) + suffix))
            for suffix in ("", "-wal", "-shm")
        }
        try:
            self._initialize_database()
        except sqlite3.Error as error:
            self.initialization_error = str(error)
            self._record_error(f"File index database error: {error}")
            self.indexing = False
            self.index_ready.set()

    def _connect(self):
        connection = sqlite3.connect(self.database_path, timeout=2)
        connection.execute("PRAGMA busy_timeout = 2000")
        return connection

    def _initialize_database(self):
        with sqlite3.connect(self.database_path, timeout=2) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS indexed_files (
                    id INTEGER PRIMARY KEY,
                    path TEXT NOT NULL,
                    path_key TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    name_key TEXT NOT NULL,
                    modified_ns INTEGER NOT NULL,
                    size INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE VIRTUAL TABLE IF NOT EXISTS file_index
                USING fts5(path, name, tokenize='unicode61')
                """
            )

    def start(self, roots, startup_errors=()):
        self.roots = list(roots)
        for error in startup_errors:
            self._record_error(error)
        if self.initialization_error is not None:
            return

        self.worker = threading.Thread(
            target=self._run,
            name="EdgarFileIndexer",
            daemon=True,
        )
        try:
            self.worker.start()
        except RuntimeError as error:
            self._record_error(f"File indexing couldn't be started: {error}")
            self._set_indexing(False)
            self.index_ready.set()

    def _record_error(self, error):
        message = str(error)
        with self.errors_lock:
            if message not in self.error_set:
                self.error_set.add(message)
                self.errors.append(message)

    def _set_indexing(self, value):
        with self.status_lock:
            self.indexing = value

    def status(self):
        with self.status_lock:
            indexing = self.indexing
        with self.errors_lock:
            errors = list(self.errors)
        return indexing, errors

    def _start_observer(self):
        handler = FileIndexEventHandler(self.events)
        observer = Observer()
        watched_roots = 0
        for root in self.roots:
            try:
                observer.schedule(handler, str(root), recursive=True)
                watched_roots += 1
            except (OSError, RuntimeError, ValueError) as error:
                self._record_error(f"Couldn't monitor '{root}': {error}")

        if watched_roots:
            try:
                observer.start()
                self.observer = observer
            except (OSError, RuntimeError) as error:
                observer.stop()
                self._record_error(f"File monitoring couldn't start: {error}")

    def _index_file(self, connection, path):
        path_text = os.path.abspath(os.fspath(path))
        path_key = os.path.normcase(path_text)
        if path_key in self.ignored_paths:
            return
        if any(
            part.casefold() in IGNORED_SEARCH_DIRECTORIES
            for part in Path(path_text).parent.parts
        ):
            self._delete_path(connection, path_text)
            return

        try:
            file_stat = Path(path_text).stat()
        except FileNotFoundError:
            self._delete_path(connection, path_text)
            return
        except OSError as error:
            self._record_error(error)
            return
        if not stat.S_ISREG(file_stat.st_mode):
            return

        name = Path(path_text).name
        name_key = name.casefold()
        existing = connection.execute(
            """
            SELECT id, path, modified_ns, size
            FROM indexed_files
            WHERE path_key = ?
            """,
            (path_key,),
        ).fetchone()
        if existing is not None:
            row_id, previous_path, modified_ns, size = existing
            if (
                previous_path == path_text
                and modified_ns == file_stat.st_mtime_ns
                and size == file_stat.st_size
            ):
                return
            connection.execute("DELETE FROM file_index WHERE rowid = ?", (row_id,))
            connection.execute(
                """
                UPDATE indexed_files
                SET path = ?, name = ?, name_key = ?, modified_ns = ?, size = ?
                WHERE id = ?
                """,
                (
                    path_text,
                    name,
                    name_key,
                    file_stat.st_mtime_ns,
                    file_stat.st_size,
                    row_id,
                ),
            )
        else:
            cursor = connection.execute(
                """
                INSERT INTO indexed_files
                    (path, path_key, name, name_key, modified_ns, size)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    path_text,
                    path_key,
                    name,
                    name_key,
                    file_stat.st_mtime_ns,
                    file_stat.st_size,
                ),
            )
            row_id = cursor.lastrowid

        connection.execute(
            "INSERT INTO file_index (rowid, path, name) VALUES (?, ?, ?)",
            (row_id, path_text, name),
        )

    def _delete_path(self, connection, path, include_children=False):
        path_key = os.path.normcase(os.path.abspath(os.fspath(path)))
        if include_children:
            prefix = path_key.rstrip(os.sep) + os.sep
            rows = connection.execute(
                """
                SELECT id FROM indexed_files
                WHERE path_key = ? OR substr(path_key, 1, ?) = ?
                """,
                (path_key, len(prefix), prefix),
            ).fetchall()
        else:
            rows = connection.execute(
                "SELECT id FROM indexed_files WHERE path_key = ?",
                (path_key,),
            ).fetchall()

        for (row_id,) in rows:
            connection.execute("DELETE FROM file_index WHERE rowid = ?", (row_id,))
            connection.execute("DELETE FROM indexed_files WHERE id = ?", (row_id,))

    def _scan_tree(self, connection, root):
        root = Path(root)
        if root.is_file():
            self._index_file(connection, root)
            return
        if not root.is_dir():
            self._record_error(f"'{root}' is not an accessible folder.")
            return
        if root.name.casefold() in IGNORED_SEARCH_DIRECTORIES:
            self._delete_path(connection, root, include_children=True)
            return

        processed = 0
        pending_directories = [root]
        while pending_directories:
            if self.stop_event.is_set():
                return
            directory = pending_directories.pop()
            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        if self.stop_event.is_set():
                            return
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                if entry.name.casefold() in IGNORED_SEARCH_DIRECTORIES:
                                    self._delete_path(
                                        connection,
                                        entry.path,
                                        include_children=True,
                                    )
                                else:
                                    pending_directories.append(Path(entry.path))
                            elif entry.is_file():
                                self._index_file(connection, entry.path)
                                processed += 1
                                if processed % 250 == 0:
                                    connection.commit()
                                    self.index_changed.set()
                        except OSError as error:
                            self._record_error(error)
            except OSError as error:
                self._record_error(error)

    def _process_event(self, connection, kind, path):
        if kind == "upsert":
            self._index_file(connection, path)
        elif kind == "delete":
            self._delete_path(connection, path)
        elif kind == "delete_tree":
            self._delete_path(connection, path, include_children=True)
        elif kind == "scan":
            self._scan_tree(connection, path)

    def _drain_pending_events(self, connection):
        processed = 0
        while not self.stop_event.is_set():
            try:
                kind, path = self.events.get_nowait()
            except queue.Empty:
                break
            self._process_event(connection, kind, path)
            processed += 1
            if processed % 100 == 0:
                connection.commit()
                self.index_changed.set()

    def _run(self):
        connection = None
        try:
            connection = self._connect()
            self._start_observer()
            for root in self.roots:
                if self.stop_event.is_set():
                    break
                self._scan_tree(connection, root)
                connection.commit()
                self.index_changed.set()
            self._drain_pending_events(connection)
            connection.commit()
            self.index_changed.set()
            self._set_indexing(False)
            self.index_ready.set()

            while not self.stop_event.is_set():
                try:
                    kind, path = self.events.get(timeout=0.25)
                except queue.Empty:
                    continue
                self._process_event(connection, kind, path)
                for _ in range(99):
                    try:
                        kind, path = self.events.get_nowait()
                    except queue.Empty:
                        break
                    self._process_event(connection, kind, path)
                connection.commit()
                self.index_changed.set()
        except sqlite3.Error as error:
            self._record_error(f"File index database error: {error}")
            self._set_indexing(False)
        finally:
            self._set_indexing(False)
            self.index_ready.set()
            self.index_changed.set()
            if connection is not None:
                connection.close()
            if self.observer is not None:
                self.observer.stop()

    def search(
        self,
        query,
        exact_name=False,
        root=None,
        after_id=0,
        limit=SEARCH_PAGE_SIZE,
    ):
        indexing, errors = self.status()
        if self.initialization_error is not None:
            return [], after_id, False, indexing, errors

        terms = re.findall(r"\w+", query, flags=re.UNICODE)
        if not terms:
            return [], after_id, False, indexing, errors
        if exact_name:
            match_query = " AND ".join(
                f'name : "{term}"*' for term in terms
            )
        else:
            match_query = " AND ".join(f'"{term}"*' for term in terms)

        conditions = ["file_index MATCH ?"]
        parameters: list[str | int] = [match_query]
        if after_id:
            conditions.append("file_index.rowid > ?")
            parameters.append(after_id)
        if exact_name:
            query_name = query.casefold()
            extension_prefix = query_name + "."
            conditions.append(
                "(indexed_files.name_key = ? OR "
                "substr(indexed_files.name_key, 1, length(?)) = ?)"
            )
            parameters.extend((query_name, extension_prefix, extension_prefix))
        if root is not None:
            root_key = os.path.normcase(os.path.abspath(os.fspath(root)))
            root_prefix = root_key.rstrip(os.sep) + os.sep
            conditions.append(
                "(indexed_files.path_key = ? OR "
                "substr(indexed_files.path_key, 1, length(?)) = ?)"
            )
            parameters.extend((root_key, root_prefix, root_prefix))
        where_clause = " AND ".join(conditions)

        connection = None
        try:
            connection = self._connect()
            rows = connection.execute(
                f"""
                SELECT indexed_files.id, indexed_files.path
                FROM file_index
                JOIN indexed_files ON indexed_files.id = file_index.rowid
                WHERE {where_clause}
                ORDER BY file_index.rowid
                LIMIT ?
                """,
                parameters + [limit + 1],
            ).fetchall()
        except sqlite3.Error as error:
            errors.append(f"File index search error: {error}")
            return [], after_id, False, indexing, errors
        finally:
            if connection is not None:
                connection.close()
        has_more = len(rows) > limit
        rows = rows[:limit]
        next_after_id = rows[-1][0] if rows else after_id
        return (
            [(row_id, path) for row_id, path in rows],
            next_after_id,
            has_more,
            indexing,
            errors,
        )

    def close(self):
        self.stop_event.set()
        self.index_ready.set()
        if self.observer is not None:
            self.observer.stop()