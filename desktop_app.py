
import sys
import shutil
import math
from thumbnail_studio import ThumbnailStudio

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from html import escape

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QLineEdit,
    QStackedWidget, QTextEdit, QListWidget,
    QFileDialog, QMessageBox, QComboBox,
    QDateTimeEdit, QCheckBox, QFormLayout,
    QSplitter, QProgressBar
)

from PySide6.QtCore import (
    Qt, QThread, Signal, QTimer, QDateTime
)

from PySide6.QtGui import (
    QPainter, QColor, QPen,
    QRadialGradient, QTextCursor
)

BASE_DIR = Path(__file__).resolve().parent
VIDEO_DIR = BASE_DIR / "videos"
VIDEO_DIR.mkdir(exist_ok=True)

IST = ZoneInfo("Asia/Kolkata")

# Keep real uploads disabled during UI testing.
ENABLE_REAL_UPLOADS = True

STYLE = """
QCheckBox {
    spacing: 10px;
    color: #e2e8f0;
    font-size: 14px;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border: 2px solid #38bdf8;
    border-radius: 4px;
    background-color: #0f172a;
}

QCheckBox::indicator:hover {
    border: 2px solid #ffffff;
}

QCheckBox::indicator:checked {
    background-color: #0ea5e9;
    border: 2px solid #7dd3fc;
}
QMainWindow, QWidget {
    background-color: #080e19;
    color: #e2e8f0;
    font-family: 'Segoe UI';
    font-size: 14px;
}
QLabel {
    background: transparent;
    border: none;
}
QFrame#sidebar {
    background: #0c1422;
    border-right: 1px solid #233047;
}
QFrame#panel {
    background: #101b2c;
    border: 1px solid #24344b;
    border-radius: 14px;
}
QPushButton {
    background: #142238;
    border: 1px solid #263950;
    border-radius: 8px;
    padding: 11px;
    color: #cbd5e1;
}
QPushButton:hover {
    background: #1b3650;
    color: #38bdf8;
}
QPushButton:checked {
    background: #12334c;
    color: #38bdf8;
    border: 1px solid #38bdf8;
}
QPushButton#primary {
    background: #0284c7;
    color: white;
    font-weight: bold;
}
QPushButton#primary:hover {
    background: #0ea5e9;
}
QPushButton:disabled,
QPushButton#primary:disabled {
    background: #1e293b;
    color: #64748b;
}
QLineEdit, QTextEdit, QListWidget,
QComboBox, QDateTimeEdit {
    background: #0d1727;
    border: 1px solid #293b52;
    border-radius: 8px;
    padding: 10px;
    color: #e2e8f0;
    selection-background-color: #0284c7;
}
QLineEdit:focus, QTextEdit:focus {
    border: 1px solid #38bdf8;
}
QListWidget::item {
    padding: 10px;
    border-radius: 5px;
}
QListWidget::item:selected {
    background: #12334c;
    color: #38bdf8;
}
QProgressBar {
    background: #142238;
    border: none;
    border-radius: 4px;
    max-height: 6px;
}
QProgressBar::chunk {
    background: #38bdf8;
    border-radius: 4px;
}
QScrollBar:vertical {
    background: #0c1422;
    width: 9px;
}
QScrollBar::handle:vertical {
    background: #334155;
    border-radius: 4px;
    min-height: 25px;
}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0px;
}
"""


# ==========================================
# SHARED BACKGROUND WORKER
# ==========================================

class TaskWorker(QThread):

    result = Signal(object)
    failed = Signal(str)

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.task = task

    def run(self):
        try:
            result = self.task()

            if isinstance(result, dict):
                if result.get("success") is False:
                    raise RuntimeError(
                        result.get("error", "Task failed")
                        + "\n"
                        + result.get("message", "")
                    )

            self.result.emit(result)

        except Exception as error:
            self.failed.emit(
                f"{type(error).__name__}: {error}"
            )


# ==========================================
# ANIMATED AI CORE
# ==========================================

class AICore(QWidget):

    def __init__(self):
        super().__init__()

        self.setMinimumSize(200, 200)
        self.setMaximumHeight(260)

        self.phase = 0.0
        self.active = False

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(50)

    def animate(self):
        self.phase += 0.12 if self.active else 0.035
        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.translate(
            self.width() / 2,
            self.height() / 2
        )

        pulse = math.sin(self.phase) * 5

        for i in range(5):

            radius = 40 + i * 12 + pulse

            color = QColor("#38bdf8")
            color.setAlpha(125 - i * 21)

            painter.setPen(QPen(color, 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)

            painter.drawEllipse(
                int(-radius),
                int(-radius),
                int(radius * 2),
                int(radius * 2)
            )

        gradient = QRadialGradient(0, 0, 43)
        gradient.setColorAt(0, QColor("#e0f2fe"))
        gradient.setColorAt(0.3, QColor("#38bdf8"))
        gradient.setColorAt(0.7, QColor("#0369a1"))
        gradient.setColorAt(1, QColor("#101b2c"))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawEllipse(-43, -43, 86, 86)

        for i in range(3):

            angle = self.phase + i * 2.094
            x = math.cos(angle) * 87
            y = math.sin(angle) * 87

            painter.setBrush(QColor("#7dd3fc"))
            painter.drawEllipse(
                int(x - 4), int(y - 4), 8, 8
            )


# ==========================================
# MAIN APPLICATION
# ==========================================

class CreatorAI(QMainWindow):

    def __init__(self):
        super().__init__()

        self.busy = False
        self.worker = None
        self.preview_data = None
        self.editor_version = None
        self.editor_dirty = False
        self.loading_editor = False
        self.action_buttons = []
        self.stat_labels = {}
        self.task_callback = None

        self.setWindowTitle(
            "Creator AI | Creator Studio"
        )

        self.resize(1450, 900)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(STYLE)

        root = QWidget()
        self.setCentralWidget(root)

        main = QHBoxLayout(root)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(225)

        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 25, 18, 20)
        side.setSpacing(12)

        logo = QLabel("CREATOR AI")
        logo.setStyleSheet(
            "font-size:27px;"
            "font-weight:800;color:#38bdf8;"
        )

        side.addWidget(logo)

        subtitle = QLabel("INTELLIGENT CREATOR STUDIO")
        subtitle.setStyleSheet(
            "font-size:10px;color:#64748b;"
        )

        side.addWidget(subtitle)
        side.addSpacing(25)

        self.pages = QStackedWidget()
        self.nav_buttons = []

        names = [
            "Dashboard",
            "AI Assistant",
            "Video Studio",
            "Publishing",
            "Thumbnail Studio",
            "Analytics",
            "Settings"
        ]

        for index, name in enumerate(names):

            button = QPushButton(name)
            button.setCheckable(True)
            button.setStyleSheet("text-align:left;")

            button.clicked.connect(
                lambda checked=False, i=index:
                self.switch_page(i)
            )

            self.nav_buttons.append(button)
            side.addWidget(button)

        side.addStretch()

        self.connection_label = QLabel(
            "● YouTube not checked"
        )

        self.connection_label.setWordWrap(True)
        side.addWidget(self.connection_label)

        version = QLabel("Creator AI • v1.0")
        version.setStyleSheet("color:#64748b;")
        side.addWidget(version)

        self.pages.addWidget(self.dashboard_page())
        self.pages.addWidget(self.assistant_page())
        self.pages.addWidget(self.video_page())
        self.pages.addWidget(self.publishing_page())

        self.thumbnail_studio = ThumbnailStudio(
            live_uploads=ENABLE_REAL_UPLOADS
        )

        self.pages.addWidget(self.thumbnail_studio)

        self.pages.addWidget(self.analytics_page())
        self.pages.addWidget(self.settings_page())

        main.addWidget(sidebar)
        main.addWidget(self.pages, 1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(180)
        self.progress.hide()

        self.statusBar().addPermanentWidget(
            self.progress
        )

        self.switch_page(0)
        self.refresh_library()
        self.load_metadata()

        QTimer.singleShot(500, self.refresh_stats)

    # ======================================
    # COMMON UI HELPERS
    # ======================================

    def page(self, title, subtitle):

        page = QWidget()
        layout = QVBoxLayout(page)

        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(16)

        heading = QLabel(title)
        heading.setStyleSheet(
            "font-size:30px;font-weight:700;"
        )

        description = QLabel(subtitle)
        description.setStyleSheet("color:#94a3b8;")
        description.setWordWrap(True)

        layout.addWidget(heading)
        layout.addWidget(description)

        return page, layout

    def button(self, text, callback, primary=False):

        button = QPushButton(text)

        if primary:
            button.setObjectName("primary")

        button.clicked.connect(
            lambda checked=False: callback()
        )

        self.action_buttons.append(button)

        return button

    def panel(self):

        frame = QFrame()
        frame.setObjectName("panel")

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 20, 20, 20)

        return frame, layout

        
    def switch_page(self, index):

        if self.busy or self.thumbnail_studio.busy:

            self.show_error(
                "Wait for the current operation to finish."
            )

            for i, button in enumerate(self.nav_buttons):
                button.setChecked(
                    i == self.pages.currentIndex()
                )

            return

        self.pages.setCurrentIndex(index)

        if self.pages.currentWidget() is self.thumbnail_studio:
            self.thumbnail_studio.refresh_target()

        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)



    def show_error(self, message):

        QMessageBox.warning(
            self,
            "Creator AI",
            str(message)
        )

    def run_task(self, task, callback, label):

        if self.busy or self.thumbnail_studio.busy:
            return

        self.busy = True
        self.task_callback = callback

        for button in self.action_buttons:
            button.setEnabled(False)

        self.message_input.setEnabled(False)
        self.core.active = True
        self.progress.show()

        self.statusBar().showMessage(label)

        self.worker = TaskWorker(task, self)

        self.worker.result.connect(
            self.handle_task_result
        )

        self.worker.failed.connect(
            self.handle_task_error
        )

        self.worker.finished.connect(
            self.finish_task
        )

        self.worker.start()

    def handle_task_result(self, result):

        try:
            self.task_callback(result)

        except Exception as error:
            self.show_error(str(error))

    def handle_task_error(self, error):

        self.statusBar().showMessage(
            "Operation failed"
        )

        self.show_error(error)

    def finish_task(self):

        self.busy = False

        for button in self.action_buttons:
            button.setEnabled(True)

        self.message_input.setEnabled(True)
        self.core.active = False
        self.progress.hide()

        self.send_button.setText("Send")

        self.update_upload_button()

        if self.worker:
            self.worker.deleteLater()
            self.worker = None

        self.task_callback = None

    # ======================================
    # DASHBOARD
    # ======================================

    def stat_card(self, key, name):

        card, layout = self.panel()

        label = QLabel(name)
        label.setStyleSheet("color:#94a3b8;")

        value = QLabel("—")
        value.setStyleSheet(
            "font-size:38px;font-weight:700;"
            "color:#38bdf8;"
        )

        layout.addWidget(label)
        layout.addWidget(value)

        self.stat_labels[key] = value

        return card

    def dashboard_page(self):

        page, layout = self.page(
            "Creator Command Center",
            "Your intelligent YouTube workspace."
        )

        toolbar = QHBoxLayout()

        self.channel_name = QLabel("Market Autopsy")
        self.channel_name.setStyleSheet(
            "font-size:20px;font-weight:600;"
        )

        toolbar.addWidget(self.channel_name)
        toolbar.addStretch()

        toolbar.addWidget(
            self.button(
                "Refresh statistics",
                self.refresh_stats
            )
        )

        layout.addLayout(toolbar)

        stats = QHBoxLayout()

        stats.addWidget(
            self.stat_card("subscribers", "Subscribers")
        )

        stats.addWidget(
            self.stat_card("views", "Total Views")
        )

        stats.addWidget(
            self.stat_card("videos", "Published Videos")
        )

        layout.addLayout(stats)

        hero, hero_layout = self.panel()

        hero_layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.core = AICore()
        hero_layout.addWidget(self.core)

        title = QLabel("YOUR AI CREATOR ASSISTANT")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            "font-size:23px;font-weight:700;"
            "color:#38bdf8;"
        )

        hero_layout.addWidget(title)

        tagline = QLabel(
            "Create. Analyze. Optimize. Publish."
        )

        tagline.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        hero_layout.addWidget(tagline)

        hero_layout.addWidget(
            self.button(
                "Launch AI Assistant",
                lambda: self.switch_page(1),
                True
            )
        )

        layout.addWidget(hero, 1)

        return page

    def refresh_stats(self):

        def task():
            from action_engine import (
                fetch_channel_statistics
            )

            return fetch_channel_statistics()

        self.connection_label.setText(
            "● Checking YouTube..."
        )

        self.run_task(
            task,
            self.display_stats,
            "Retrieving YouTube statistics..."
        )

    def display_stats(self, data):

        self.channel_name.setText(data["channel"])

        for key, label in self.stat_labels.items():

            value = data.get(key)

            try:
                label.setText(f"{int(value):,}")

            except (TypeError, ValueError):
                label.setText("Unavailable")

        self.connection_label.setText(
            "● YouTube connected"
        )

        self.connection_label.setStyleSheet(
            "color:#34d399;"
        )

        self.analytics_text.setPlainText(
            f"Channel: {data['channel']}\n\n"
            f"Subscribers: {data.get('subscribers')}\n"
            f"Total views: {data.get('views')}\n"
            f"Published videos: {data.get('videos')}\n\n"
            f"Last refreshed: "
            f"{datetime.now(IST):%d %b %Y, %I:%M %p} IST"
        )

        self.statusBar().showMessage(
            "YouTube statistics updated"
        )

    # ======================================
    # AI ASSISTANT
    # ======================================

    def assistant_page(self):

        page, layout = self.page(
            "AI Assistant",
            "Your personal content creation companion."
        )

        self.chat = QTextEdit()
        self.chat.setReadOnly(True)

        self.add_chat(
            "CREATOR AI",
            "Hey bro! Ready to create something today?",
            "#38bdf8"
        )

        layout.addWidget(self.chat, 1)

        row = QHBoxLayout()

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText(
            "Ask Creator AI anything..."
        )

        self.message_input.returnPressed.connect(
            self.send_message
        )

        self.send_button = self.button(
            "Send",
            self.send_message,
            True
        )

        self.send_button.setFixedWidth(120)

        row.addWidget(self.message_input, 1)
        row.addWidget(self.send_button)

        layout.addLayout(row)

        return page

    def add_chat(self, name, message, color):

        cursor = self.chat.textCursor()
        cursor.movePosition(
            QTextCursor.MoveOperation.End
        )

        cursor.insertHtml(
            f'<p style="color:{color};">'
            f'<b>{escape(name)}</b></p>'
        )

        cursor.insertBlock()

        # Native Qt Markdown formatting.
        # Raw HTML from AI responses is disabled.

        from PySide6.QtGui import QTextDocument

        features = (
            QTextDocument.MarkdownFeature.MarkdownDialectGitHub
            | QTextDocument.MarkdownFeature.MarkdownNoHTML
        )

        cursor.insertMarkdown(
            str(message),
            features
        )

        cursor.insertBlock()
        cursor.insertBlock()

        self.chat.setTextCursor(cursor)
        self.chat.ensureCursorVisible()

    def send_message(self):

        if self.busy:
            return

        message = self.message_input.text().strip()

        if not message:
            return

        if not self.check_unsaved_metadata():
            return

        self.invalidate_preview()

        self.add_chat("YOU", message, "#a78bfa")
        self.message_input.clear()
        self.send_button.setText("Thinking...")

        def task():
            from assistant_engine import ask_assistant

            return ask_assistant(message)

        self.run_task(
            task,
            self.display_reply,
            "Creator AI is thinking..."
        )

    def display_reply(self, reply):

        self.add_chat(
            "CREATOR AI",
            reply or "No response received.",
            "#38bdf8"
        )

        self.load_metadata()

        self.statusBar().showMessage(
            "AI response received"
        )

    # ======================================
    # VIDEO STUDIO
    # ======================================

    def video_page(self):

        page, layout = self.page(
            "Video Studio",
            "Manage videos and generate YouTube metadata."
        )

        splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        library, left = self.panel()

        left.addWidget(QLabel("LOCAL VIDEO LIBRARY"))

        self.video_list = QListWidget()
        left.addWidget(self.video_list, 1)

        left.addWidget(
            self.button(
                "Import video",
                self.import_video
            )
        )

        left.addWidget(
            self.button(
                "Refresh library",
                self.refresh_library
            )
        )

        left.addWidget(
            self.button(
                "Analyze selected video",
                self.analyze_video,
                True
            )
        )

        splitter.addWidget(library)

        editor, right = self.panel()

        self.project_label = QLabel("No active project")
        self.project_label.setWordWrap(True)

        self.project_label.setStyleSheet(
            "color:#38bdf8;font-weight:600;"
        )

        right.addWidget(self.project_label)

        form = QFormLayout()

        self.title_input = QLineEdit()
        self.title_input.setMaxLength(100)

        self.description_input = QTextEdit()
        self.description_input.setMinimumHeight(110)

        self.hashtags_input = QLineEdit()
        self.tags_input = QTextEdit()
        self.tags_input.setMaximumHeight(85)

        form.addRow("Title", self.title_input)

        form.addRow(
            "Description",
            self.description_input
        )

        form.addRow(
            "Hashtags",
            self.hashtags_input
        )

        form.addRow(
            "Tags",
            self.tags_input
        )

        right.addLayout(form)

        self.analysis_output = QTextEdit()
        self.analysis_output.setReadOnly(True)

        right.addWidget(QLabel("VIDEO ANALYSIS"))
        right.addWidget(self.analysis_output, 1)

        row = QHBoxLayout()

        row.addWidget(
            self.button(
                "Reload saved project",
                self.reload_metadata
            )
        )

        row.addWidget(
            self.button(
                "Save metadata",
                self.save_metadata,
                True
            )
        )

        right.addLayout(row)

        for field in [
            self.title_input,
            self.description_input,
            self.hashtags_input,
            self.tags_input
        ]:
            field.textChanged.connect(
                self.metadata_changed
            )

        splitter.addWidget(editor)
        splitter.setSizes([320, 850])

        layout.addWidget(splitter, 1)

        return page

    def refresh_library(self):

        from action_engine import list_available_videos

        result = list_available_videos()

        self.video_list.clear()

        self.video_list.addItems(
            result.get("videos", [])
        )

    def import_video(self):

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import video",
            "",
            "Videos (*.mp4 *.mov *.avi *.mkv *.webm)"
        )

        if not filename:
            return

        source = Path(filename).resolve()
        destination = VIDEO_DIR / source.name

        if source == destination.resolve():
            self.refresh_library()
            return

        if destination.exists():
            self.show_error(
                "A video with this filename already exists."
            )
            return

        if source.stat().st_size > shutil.disk_usage(
            VIDEO_DIR
        ).free:
            self.show_error("Not enough disk space.")
            return

        answer = QMessageBox.question(
            self,
            "Import video",
            f"Copy this video into the library?\n\n"
            f"Additional storage: "
            f"{source.stat().st_size / 1024**2:.1f} MB"
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        def task():

            try:
                with source.open("rb") as src:
                    with destination.open("xb") as dst:
                        shutil.copyfileobj(src, dst)

            except Exception:
                # A partial copy may remain if copying fails.
                raise

            return {"success": True}

        self.run_task(
            task,
            lambda result: self.refresh_library(),
            "Importing video..."
        )

    def analyze_video(self):

        item = self.video_list.currentItem()

        if not item:
            self.show_error("Select a video first.")
            return

        if not self.check_unsaved_metadata():
            return

        filename = item.text()

        answer = QMessageBox.question(
            self,
            "Analyze video",
            "Analyze this video using Gemini?\n\n"
            "This replaces the current active project."
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.invalidate_preview()

        def task():

            from assistant_engine import ask_assistant

            return ask_assistant(
                f"Analyze the exact local video {filename!r}. "
                "Save the recommended title, description, "
                "hashtags and tags in the current project. "
                "Do not upload or prepare a publishing plan."
            )

        self.run_task(
            task,
            self.analysis_finished,
            "Analyzing video with Gemini..."
        )

    def analysis_finished(self, result):

        self.load_metadata()

        self.add_chat(
            "CREATOR AI",
            result,
            "#38bdf8"
        )

        self.statusBar().showMessage(
            "Analysis request completed. Review saved metadata."
        )

    def metadata_changed(self):

        if not self.loading_editor:
            self.editor_dirty = True
            self.invalidate_preview()

    def check_unsaved_metadata(self):

        if not self.editor_dirty:
            return True

        self.show_error(
            "You have unsaved metadata changes.\n"
            "Save or reload the project in Video Studio first."
        )

        return False

    def reload_metadata(self):

        if self.editor_dirty:

            answer = QMessageBox.question(
                self,
                "Discard changes",
                "Discard unsaved metadata changes?"
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        self.load_metadata()

    def load_metadata(self):

        from project_manager import load_project

        project = load_project() or {}

        self.loading_editor = True

        try:

            self.editor_version = project.get("updated_at")

            self.project_label.setText(
                "Active project: "
                + project.get("video", "None")
            )

            self.title_input.setText(
                project.get("title", "")
            )

            self.description_input.setPlainText(
                project.get("description", "")
            )

            self.hashtags_input.setText(
                ", ".join(project.get("hashtags", []))
            )

            self.tags_input.setPlainText(
                ", ".join(project.get("tags", []))
            )

            self.analysis_output.setPlainText(
                project.get("analysis", "")
            )

        finally:

            self.loading_editor = False
            self.editor_dirty = False

    def save_metadata(self):

        from project_manager import (
            load_project,
            update_project_metadata
        )

        project = load_project()

        if not project:
            self.show_error("No active project.")
            return

        if project.get("updated_at") != self.editor_version:
            self.show_error(
                "Project changed. Reload before editing."
            )
            return

        if project.get("status") in {
            "uploading", "uploaded",
            "scheduled", "upload_uncertain"
        }:
            self.show_error(
                "This project's upload state prevents editing."
            )
            return

        hashtags = [
            tag.strip().lstrip("#")
            for tag in self.hashtags_input.text().split(",")
            if tag.strip()
        ]

        tags = [
            tag.strip()
            for tag in self.tags_input.toPlainText().split(",")
            if tag.strip()
        ]

        result = update_project_metadata(
            title=self.title_input.text(),
            description=self.description_input.toPlainText(),
            hashtags=hashtags,
            tags=tags
        )

        if not result.get("success"):
            self.show_error(result.get("error"))
            return

        self.invalidate_preview()
        self.load_metadata()

        self.statusBar().showMessage(
            "Metadata saved successfully"
        )

    # ======================================
    # PUBLISHING STUDIO
    # ======================================

    def publishing_page(self):

        page, layout = self.page(
            "Publishing Studio",
            "Review the exact upload details before approval."
        )

        controls, control_layout = self.panel()

        form = QFormLayout()

        self.publish_mode = QComboBox()
        self.publish_mode.addItems(
            ["Scheduled", "Private"]
        )

        self.schedule_time = QDateTimeEdit()

        self.schedule_time.setCalendarPopup(True)

        self.schedule_time.setDisplayFormat(
            "dd MMM yyyy, hh:mm AP"
        )

        tomorrow = datetime.now(IST)

        initial = QDateTime.fromString(
            tomorrow.strftime("%Y-%m-%d %H:%M"),
            "yyyy-MM-dd HH:mm"
        ).addDays(1)

        self.schedule_time.setDateTime(initial)

        form.addRow("Publishing mode", self.publish_mode)

        form.addRow(
            "Date and time (IST)",
            self.schedule_time
        )

        control_layout.addLayout(form)

        self.publish_mode.currentIndexChanged.connect(
            self.mode_changed
        )

        self.schedule_time.dateTimeChanged.connect(
            self.invalidate_preview
        )

        row = QHBoxLayout()

        row.addWidget(
            self.button(
                "Prepare new plan",
                self.prepare_plan,
                True
            )
        )

        row.addWidget(
            self.button(
                "Load saved preview",
                self.load_preview
            )
        )

        control_layout.addLayout(row)

        layout.addWidget(controls)

        self.publish_preview = QTextEdit()
        self.publish_preview.setReadOnly(True)

        self.publish_preview.setPlainText(
            "Prepare a publishing plan or load "
            "your existing saved preview."
        )

        layout.addWidget(self.publish_preview, 1)

        self.approval_check = QCheckBox(
            "I have reviewed the exact video, metadata, "
            "audience setting and publishing time."
        )

        self.approval_check.toggled.connect(
            self.update_upload_button
        )

        layout.addWidget(self.approval_check)

        self.upload_button = self.button(
            "Approve and upload",
            self.approve_upload,
            True
        )

        self.upload_button.setEnabled(False)

        layout.addWidget(self.upload_button)

        warning = QLabel(
            "LIVE MODE: Real YouTube uploads are enabled."
            if ENABLE_REAL_UPLOADS
            else "TEST MODE: Real YouTube uploads are disabled."
        )

        warning.setStyleSheet(
            "color:#22c55e;"
            if ENABLE_REAL_UPLOADS
            else "color:#fbbf24;"
        )

        layout.addWidget(warning)

        return page

    def mode_changed(self):

        self.schedule_time.setEnabled(
            self.publish_mode.currentText() == "Scheduled"
        )

        self.invalidate_preview()

    def invalidate_preview(self, *args):

        self.preview_data = None

        if hasattr(self, "approval_check"):

            self.approval_check.setChecked(False)

            self.publish_preview.setPlainText(
                "Preview invalidated. Load or prepare "
                "a new publishing preview."
            )

            self.update_upload_button()

    def prepare_plan(self):

        if not self.check_unsaved_metadata():
            return

        from publishing_engine import prepare_publishing_plan
        from project_manager import load_project

        project = load_project() or {}

        if project.get("status") in {
            "uploading", "uploaded",
            "scheduled", "upload_uncertain"
        }:
            self.show_error(
                "This project has a previous upload state."
            )
            return

        mode = self.publish_mode.currentText().lower()

        date = self.schedule_time.date().toString(
            "yyyy-MM-dd"
        )

        time = self.schedule_time.time().toString(
            "HH:mm"
        )

        self.invalidate_preview()

        result = prepare_publishing_plan(
            mode=mode,
            date=date,
            time=time
        )

        if not result.get("success"):
            self.show_error(result.get("error"))
            return

        self.load_metadata()
        self.load_preview()

    def load_preview(self):

        if not self.check_unsaved_metadata():
            return

        self.invalidate_preview()

        def task():

            from approval_engine import (
                get_publishing_preview
            )

            return get_publishing_preview()

        self.run_task(
            task,
            self.display_preview,
            "Validating publishing preview..."
        )

    def display_preview(self, result):

        preview = result["preview"]

        self.publish_mode.setCurrentText(
            "Scheduled"
            if preview["mode"] == "scheduled"
            else "Private"
        )

        if preview.get("publish_at"):

            scheduled = datetime.fromisoformat(
                preview["publish_at"].replace(
                    "Z", "+00:00"
                )
            ).astimezone(IST)

            self.schedule_time.setDateTime(
                QDateTime.fromString(
                    scheduled.strftime(
                        "%Y-%m-%d %H:%M"
                    ),
                    "yyyy-MM-dd HH:mm"
                )
            )

        self.preview_data = result

        self.publish_preview.setPlainText(
            "FINAL PUBLISHING PREVIEW\n\n"
            f"Video: {preview['video']}\n"
            f"Mode: {preview['mode']}\n"
            f"Publishing: {preview['display_time']}\n"
            f"Category ID: {preview['category_id']}\n"
            "Audience: Not made for kids\n\n"
            f"TITLE\n{preview['title']}\n\n"
            f"DESCRIPTION\n{preview['description']}\n\n"
            f"TAGS\n{', '.join(preview['tags'])}\n\n"
            "Review everything before approval."
        )

        self.approval_check.setChecked(False)

        self.update_upload_button()

        self.statusBar().showMessage(
            "Publishing preview verified"
        )

    def update_upload_button(self, *args):

        if not hasattr(self, "upload_button"):
            return

        self.upload_button.setEnabled(
            ENABLE_REAL_UPLOADS
            and not self.busy
            and self.preview_data is not None
            and self.approval_check.isChecked()
            and not self.editor_dirty
        )

    def approve_upload(self):

        if not ENABLE_REAL_UPLOADS:
            self.show_error("Real uploads are disabled.")
            return

        if self.busy or self.editor_dirty:
            return

        if not self.preview_data:
            return

        if not self.approval_check.isChecked():
            return

        preview = self.preview_data["preview"]
        fingerprint = self.preview_data["fingerprint"]

        answer = QMessageBox.question(
            self,
            "Final upload confirmation",
            f"Upload this video to YouTube?\n\n"
            f"{preview['title']}\n\n"
            f"{preview['display_time']}\n\n"
            "Confirm that this is not a duplicate upload.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        def task():

            from approval_engine import (
                execute_approved_upload
            )

            return execute_approved_upload(
                fingerprint=fingerprint,
                confirmed=True
            )

        self.invalidate_preview()

        self.run_task(
            task,
            self.upload_finished,
            "Uploading video to YouTube..."
        )

    def upload_finished(self, result):

        self.load_metadata()

        self.publish_preview.setPlainText(
            f"Upload result: {result['status']}\n\n"
            f"Video ID: {result['video_id']}\n"
            f"URL: {result['video_url']}\n"
            f"Privacy: {result.get('privacy_status')}\n"
            f"Schedule confirmed: "
            f"{result.get('schedule_confirmed')}\n"
            f"YouTube publishing time: "
            f"{result.get('publish_at')}\n\n"
            "Verify the result in YouTube Studio."
        )

        self.statusBar().showMessage(
            "YouTube upload request completed"
        )

    # ======================================
    # ANALYTICS
    # ======================================

    def analytics_page(self):

        page, layout = self.page(
            "Channel Analytics",
            "Live statistics from your YouTube channel."
        )

        self.analytics_text = QTextEdit()
        self.analytics_text.setReadOnly(True)

        self.analytics_text.setPlainText(
            "Refresh to retrieve channel statistics."
        )

        layout.addWidget(self.analytics_text, 1)

        layout.addWidget(
            self.button(
                "Refresh channel statistics",
                self.refresh_stats,
                True
            )
        )

        note = QLabel(
            "Historical charts, watch time and retention "
            "require additional analytics data."
        )

        note.setWordWrap(True)
        layout.addWidget(note)

        return page

    # ======================================
    # SETTINGS
    # ======================================

    def settings_page(self):

        page, layout = self.page(
            "Settings",
            "Manage your Creator AI workspace."
        )

        panel, content = self.panel()

        info = QTextEdit()
        info.setReadOnly(True)

        info.setPlainText(
            "CREATOR AI v1.0\n\n"
            "AI Model: Gemini 3.5 Flash-Lite\n"
            "Channel: Market Autopsy\n"
            "Timezone: Indian Standard Time\n"
            "Voice output: Disabled\n"
            "Real uploads: "
            + ("Enabled" if ENABLE_REAL_UPLOADS else "Disabled")
            + "\n\nWorkspace:\n"
            + str(BASE_DIR)
            + "\n\nVideo library:\n"
            + str(VIDEO_DIR)
            + "\n\n"
            "AI intelligence uses cloud APIs.\n"
            "No additional local AI model required."
        )

        content.addWidget(info)

        layout.addWidget(panel, 1)

        return page

    # ======================================
    # SAFE EXIT
    # ======================================

    def closeEvent(self, event):

        if self.busy:

            self.show_error(
                "Wait for the current operation to finish."
            )

            event.ignore()
            return

        if self.editor_dirty:

            answer = QMessageBox.question(
                self,
                "Unsaved changes",
                "Exit without saving metadata changes?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return

        super().closeEvent(event)


# ==========================================
# APPLICATION STARTUP
# ==========================================

if __name__ == "__main__":

    print("[SYSTEM] Starting Creator AI Desktop...")

    app = QApplication(sys.argv)

    window = CreatorAI()
    window.showMaximized()

    print("[SUCCESS] Creator AI Desktop launched.")

    sys.exit(app.exec())
