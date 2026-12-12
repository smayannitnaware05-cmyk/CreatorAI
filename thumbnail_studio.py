
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256

from PySide6.QtCore import Qt, QThread, Signal

from PySide6.QtGui import (
    QPixmap,
    QKeySequence,
    QShortcut,
    QPainter
)

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QCheckBox,
    QMessageBox,
    QScrollArea,
    QSizePolicy
)

from project_manager import load_project
from thumbnail_manager import prepare_thumbnail
from youtube_manager import upload_thumbnail


# ==========================================
# RESPONSIVE IMAGE PREVIEW
# ==========================================

class ThumbnailPreview(QWidget):

    def __init__(self):

        super().__init__()

        self.pixmap = QPixmap()

        self.message = (
            "Drag and drop your thumbnail here\n"
            "or press Ctrl + V"
        )

        self.setMinimumHeight(260)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

    def set_image(self, pixmap):

        self.pixmap = pixmap
        self.update()

    def clear_image(self, message=None):

        self.pixmap = QPixmap()

        if message:
            self.message = message

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        from PySide6.QtGui import QColor, QPen

        area = self.rect().adjusted(2, 2, -2, -2)

        painter.setBrush(QColor("#101b2c"))

        pen = QPen(QColor("#38bdf8"))
        pen.setWidth(2)
        pen.setStyle(Qt.PenStyle.DashLine)

        painter.setPen(pen)

        painter.drawRoundedRect(
            area, 12, 12
        )

        if self.pixmap.isNull():

            painter.setPen(QColor("#e2e8f0"))

            font = painter.font()
            font.setPointSize(13)
            painter.setFont(font)

            painter.drawText(
                area,
                Qt.AlignmentFlag.AlignCenter,
                self.message
            )

        else:

            available_width = max(
                1, self.width() - 32
            )

            available_height = max(
                1, self.height() - 32
            )

            scaled = self.pixmap.scaled(
                available_width,
                available_height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            x = (
                self.width() - scaled.width()
            ) // 2

            y = (
                self.height() - scaled.height()
            ) // 2

            painter.drawPixmap(x, y, scaled)

        painter.end()


# ==========================================
# BACKGROUND UPLOAD WORKER
# ==========================================

class ThumbnailWorker(QThread):

    completed = Signal(object)
    failed = Signal(str)

    def __init__(
        self,
        video_id,
        path,
        fingerprint
    ):

        super().__init__()

        self.video_id = video_id
        self.path = path
        self.fingerprint = fingerprint

    def run(self):

        try:

            current_hash = sha256(
                Path(self.path).read_bytes()
            ).hexdigest()

            if current_hash != self.fingerprint:

                raise ValueError(
                    "Thumbnail changed after review."
                )

            result = upload_thumbnail(
                self.video_id,
                self.path
            )

            self.completed.emit(result)

        except Exception as error:

            self.failed.emit(str(error))


# ==========================================
# THUMBNAIL STUDIO
# ==========================================

class ThumbnailStudio(QWidget):

    def __init__(self, live_uploads=False):

        super().__init__()

        self.live_uploads = live_uploads

        self.thumbnail_path = None
        self.fingerprint = None

        self.video_id = None
        self.video_title = ""

        self.worker = None
        self.busy = False

        self.setAcceptDrops(True)

        # Main layout

        main_layout = QVBoxLayout(self)

        main_layout.setContentsMargins(
            0, 0, 0, 0
        )

        # Scrollable content

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setFrameShape(
            QScrollArea.Shape.NoFrame
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        scroll.setStyleSheet(
            "QScrollArea {"
            "background:transparent;"
            "border:none;"
            "}"
        )

        main_layout.addWidget(scroll)

        content = QWidget()

        scroll.setWidget(content)

        layout = QVBoxLayout(content)

        layout.setContentsMargins(
            18, 16, 18, 16
        )

        layout.setSpacing(16)

        # Heading

        heading = QLabel("Thumbnail Studio")

        heading.setStyleSheet(
            "font-size:28px;"
            "font-weight:bold;"
            "color:#f1f5f9;"
        )

        layout.addWidget(heading)

        subtitle = QLabel(
            "Import, preview and upload "
            "your custom thumbnail."
        )

        subtitle.setWordWrap(True)

        layout.addWidget(subtitle)

        # Target video

        self.target_label = QLabel(
            "No uploaded video selected."
        )

        self.target_label.setWordWrap(True)

        self.target_label.setStyleSheet(
            "background:#152235;"
            "padding:16px;"
            "border-radius:10px;"
            "color:#38bdf8;"
        )

        layout.addWidget(self.target_label)

        self.refresh_button = QPushButton(
            "Load current YouTube video"
        )

        self.refresh_button.clicked.connect(
            self.refresh_target
        )

        layout.addWidget(self.refresh_button)

        # Responsive preview

        self.preview = ThumbnailPreview()

        layout.addWidget(self.preview, 1)

        # Separate button area

        buttons = QHBoxLayout()

        buttons.setSpacing(14)

        self.import_button = QPushButton(
            "Import Image"
        )

        self.import_button.setMinimumHeight(42)

        self.import_button.clicked.connect(
            self.import_image
        )

        buttons.addWidget(self.import_button)

        self.paste_button = QPushButton(
            "Paste Image"
        )

        self.paste_button.setMinimumHeight(42)

        self.paste_button.clicked.connect(
            self.paste_image
        )

        buttons.addWidget(self.paste_button)

        layout.addLayout(buttons)

        # Image information

        self.info = QLabel(
            "Supported formats: JPG, PNG, WebP"
        )

        self.info.setWordWrap(True)

        layout.addWidget(self.info)

        # Approval checkbox

        self.approval = QCheckBox(
            "I approve this thumbnail "
            "for the selected video."
        )

        self.approval.setStyleSheet(
            """
            QCheckBox {
                spacing: 10px;
                color: #e2e8f0;
            }

            QCheckBox::indicator {
                width: 21px;
                height: 21px;
                border-radius: 4px;
                border: 2px solid #64748b;
                background: #0b1220;
            }

            QCheckBox::indicator:checked {
                background: #22c55e;
                border: 2px solid #86efac;
            }

            QCheckBox::indicator:unchecked:hover {
                border: 2px solid #38bdf8;
            }
            """
        )

        self.approval.stateChanged.connect(
            self.update_button
        )

        layout.addWidget(self.approval)

        # Upload button

        self.upload_button = QPushButton(
            "Upload Thumbnail to YouTube"
        )

        self.upload_button.setMinimumHeight(44)

        self.upload_button.setEnabled(False)

        self.upload_button.setStyleSheet(
            """
            QPushButton {
                background: #0284c7;
                color: white;
                font-weight: bold;
                border-radius: 8px;
                padding: 10px;
            }

            QPushButton:hover {
                background: #0369a1;
            }

            QPushButton:disabled {
                background: #1e293b;
                color: #64748b;
            }
            """
        )

        self.upload_button.clicked.connect(
            self.confirm_upload
        )

        layout.addWidget(self.upload_button)

        # Status

        self.status = QLabel("Ready")

        self.status.setWordWrap(True)

        layout.addWidget(self.status)

        # Clipboard shortcut

        self.paste_shortcut = QShortcut(
            QKeySequence("Ctrl+V"),
            self
        )

        self.paste_shortcut.setContext(
            Qt.ShortcutContext.WidgetWithChildrenShortcut
        )

        self.paste_shortcut.activated.connect(
            self.paste_image
        )

        self.refresh_target()

    # ======================================
    # LOAD TARGET VIDEO
    # ======================================

    def refresh_target(self):

        if self.busy:
            return

        self.approval.setChecked(False)

        project = load_project() or {}

        self.video_id = None
        self.video_title = ""

        if project.get("status") in {
            "uploaded",
            "scheduled"
        }:

            self.video_id = project.get(
                "youtube_video_id"
            )

            self.video_title = project.get(
                "title",
                "Untitled video"
            )

        if self.video_id:

            self.target_label.setText(
                f"{self.video_title}\n"
                f"Video ID: {self.video_id}\n"
                f"Status: {project.get('status')}"
            )

        else:

            self.target_label.setText(
                "No uploaded or scheduled video "
                "in the current project."
            )

        self.update_button()

    # ======================================
    # IMPORT IMAGE
    # ======================================

    def import_image(self):

        if self.busy:
            return

        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select thumbnail",
            "",
            "Images (*.jpg *.jpeg *.png *.webp)"
        )

        if path:
            self.load_image(path)

    # ======================================
    # CLIPBOARD
    # ======================================

    def paste_image(self):

        if self.busy:
            return

        clipboard = QApplication.clipboard()

        image = clipboard.image()

        if image.isNull():

            QMessageBox.warning(
                self,
                "Clipboard",
                "No image found in the clipboard."
            )

            return

        with TemporaryDirectory() as directory:

            path = str(
                Path(directory) / "clipboard.png"
            )

            if image.save(path, "PNG"):

                self.load_image(path)

            else:

                self.status.setText(
                    "Unable to save clipboard image."
                )

    # ======================================
    # DRAG AND DROP
    # ======================================

    def dragEnterEvent(self, event):

        if (
            not self.busy
            and event.mimeData().hasUrls()
        ):

            event.acceptProposedAction()

    def dropEvent(self, event):

        if self.busy:
            return

        urls = event.mimeData().urls()

        if urls and urls[0].isLocalFile():

            self.load_image(
                urls[0].toLocalFile()
            )

            event.acceptProposedAction()

    # ======================================
    # PROCESS AND DISPLAY IMAGE
    # ======================================

    def load_image(self, path):

        if self.busy:
            return

        self.approval.setChecked(False)

        self.thumbnail_path = None
        self.fingerprint = None

        self.update_button()

        try:

            result = prepare_thumbnail(path)

            self.thumbnail_path = result["path"]

            self.fingerprint = sha256(
                Path(self.thumbnail_path).read_bytes()
            ).hexdigest()

            pixmap = QPixmap(
                self.thumbnail_path
            )

            if pixmap.isNull():

                raise ValueError(
                    "Unable to display thumbnail."
                )

            self.preview.set_image(pixmap)

            self.info.setText(
                f"1280 x 720 | JPEG | "
                f"{result['size_kb']} KB"
            )

            self.status.setText(
                "Thumbnail ready for review."
            )

            self.status.setStyleSheet(
                "color:#4ade80;"
            )

        except Exception as error:

            self.preview.clear_image(
                "Import failed."
            )

            self.thumbnail_path = None
            self.fingerprint = None

            self.info.setText(
                "No valid thumbnail loaded."
            )

            self.status.setText(str(error))

            self.status.setStyleSheet(
                "color:#f87171;"
            )

        self.update_button()

    # ======================================
    # APPROVAL CONTROL
    # ======================================

    def update_button(self, *args):

        self.upload_button.setEnabled(
            self.live_uploads
            and not self.busy
            and bool(self.video_id)
            and bool(self.thumbnail_path)
            and bool(self.fingerprint)
            and self.approval.isChecked()
        )

    # ======================================
    # CONFIRM UPLOAD
    # ======================================

    def confirm_upload(self):

        if not self.upload_button.isEnabled():
            return

        project = load_project() or {}

        if (
            project.get("youtube_video_id")
            != self.video_id

            or project.get("status") not in {
                "uploaded",
                "scheduled"
            }
        ):

            self.refresh_target()

            self.status.setText(
                "Target changed. Review again."
            )

            return

        answer = QMessageBox.question(
            self,
            "Confirm thumbnail upload",

            f"Replace the YouTube thumbnail for:\n\n"
            f"{self.video_title}\n\n"
            f"Video ID: {self.video_id}\n\n"
            "The publishing schedule will not change.",

            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,

            QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.busy = True

        for widget in (
            self.import_button,
            self.paste_button,
            self.refresh_button,
            self.approval
        ):

            widget.setEnabled(False)

        self.update_button()

        self.status.setText(
            "Uploading thumbnail to YouTube..."
        )

        self.status.setStyleSheet(
            "color:#38bdf8;"
        )

        self.worker = ThumbnailWorker(
            self.video_id,
            self.thumbnail_path,
            self.fingerprint
        )

        self.worker.completed.connect(
            self.upload_success
        )

        self.worker.failed.connect(
            self.upload_failed
        )

        self.worker.finished.connect(
            self.finish_upload
        )

        self.worker.start()

    # ======================================
    # UPLOAD SUCCESS
    # ======================================

    def upload_success(self, result):

        self.status.setText(
            "Thumbnail accepted by YouTube!"
        )

        self.status.setStyleSheet(
            "color:#4ade80;"
        )

        QMessageBox.information(
            self,
            "Success",
            "Thumbnail uploaded successfully."
        )

    # ======================================
    # UPLOAD FAILURE
    # ======================================

    def upload_failed(self, error):

        self.status.setText(
            "Thumbnail upload failed "
            "or unconfirmed: " + error
        )

        self.status.setStyleSheet(
            "color:#f87171;"
        )

        QMessageBox.warning(
            self,
            "Upload error",

            error
            + "\n\nCheck YouTube Studio "
            "before retrying."
        )

    # ======================================
    # RESTORE CONTROLS
    # ======================================

    def finish_upload(self):

        self.busy = False

        for widget in (
            self.import_button,
            self.paste_button,
            self.refresh_button,
            self.approval
        ):

            widget.setEnabled(True)

        self.approval.setChecked(False)

        self.update_button()
