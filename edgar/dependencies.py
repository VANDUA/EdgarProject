# This file holds all external imports, allows Edgar to use them

from dataclasses import dataclass
import ctypes
import json
import os
import queue
import random
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import threading
import time
import tempfile
import csv
import io
import tkinter as tk
import urllib.parse
import webbrowser

from ctypes import wintypes
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Optional

from PIL import Image, ImageTk
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

try:
    import spacy
except ImportError:
    spacy = None

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:
    DND_FILES = "DND_Files"
    TkinterDnD = None
