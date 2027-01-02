"""What If Studio 2D desktop editor with integrated AI workflow tools."""
import sys, json, math, os, shutil, hashlib, io
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QPointF, QThread, Signal, QObject
from PySide6.QtGui import QPainter, QPen, QColor, QPixmap, QImage, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QSlider, QLabel, QFileDialog, QComboBox,
    QTextEdit, QLineEdit, QMessageBox, QGroupBox, QFormLayout, QSplitter, QScrollArea, QListWidget, QInputDialog, QTabWidget)

DEFAULT={"head":[0,-100,0],"torso":[0,-70,0],"left_arm":[-12,-65,-35],"right_arm":[12,-65,35],"left_leg":[-10,0,-15],"right_leg":[10,0,15]}
LENGTH={"torso":70,"left_arm":65,"right_arm":65,"left_leg":85,"right_leg":85}

class TaskWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, task):
        super().__init__()
        self.task = task

    def run(self):
        try:
            self.finished.emit(self.task())
        except Exception as exc:
            self.failed.emit(str(exc))


class Stage(QWidget):
    prop_selected = Signal(int)
    pose_changed = Signal()
    scene_changed = Signal()
    def __init__(self):
        super().__init__()
        self.pose = {k: v[:] for k, v in DEFAULT.items()}
        self.objects = []
        self.tool = 'select'
        self.drag = None
        self.drag_actor = False
        self.object_drag = None
        self.selected_prop = -1
        self.background = '#263448'
        self.background_image = ''
        self.actor = None
        self.actor_path = ''
        self.actor_pose = {}
        self.drag_offset = QPointF()
        self.setMinimumSize(480, 300)

    def origin(self, key):
        x, y, _ = self.pose[key]
        return QPointF(self.width() / 2 + x, self.height() / 2 + y)

    def add_image_prop(self, path):
        self.objects.append({'kind': 'image', 'path': path, 'x': self.width() / 2, 'y': self.height() / 2 + 90, 'scale': 1.0, 'rotation': 0})
        self.scene_changed.emit()
        self.selected_prop = len(self.objects) - 1
        self.prop_selected.emit(self.selected_prop)
        self.update()

    def add_prop(self, kind):
        self.objects.append({'kind': kind, 'x': self.width() / 2, 'y': self.height() / 2 + 90, 'scale': 1.0, 'rotation': 0})
        self.scene_changed.emit()
        self.selected_prop = len(self.objects) - 1
        self.prop_selected.emit(self.selected_prop)
        self.update()

    def paint_prop(self, p, obj):
        from PySide6.QtCore import QRectF
        kind = obj.get('kind', 'chair')
        p.save()
        p.translate(obj.get('x', 0), obj.get('y', 0))
        p.rotate(obj.get('rotation', 0))
        p.scale(obj.get('scale', 1), obj.get('scale', 1))
        if kind == 'image':
            pixmap = QPixmap(obj.get('path', ''))
            if not pixmap.isNull():
                p.drawPixmap(-60, -60, 120, 120, pixmap)
            p.restore()
            return
        wood, dark, fabric = QColor('#b87949'), QColor('#70452f'), QColor('#4b8da8')
        p.setPen(QPen(dark, 4))
        p.setBrush(wood)
        if kind == 'sofa':
            p.setBrush(fabric); p.drawRoundedRect(QRectF(-58, -35, 116, 48), 12, 12); p.drawRoundedRect(QRectF(-68, -25, 18, 42), 7, 7); p.drawRoundedRect(QRectF(50, -25, 18, 42), 7, 7); p.setBrush(wood); p.drawLine(-45, 12, -45, 25); p.drawLine(45, 12, 45, 25)
        elif kind == 'chair':
            p.drawRoundedRect(QRectF(-22, -45, 44, 48), 6, 6); p.drawRect(QRectF(-24, -5, 48, 9)); p.drawLine(-18, 4, -22, 27); p.drawLine(18, 4, 22, 27)
        elif kind == 'table':
            p.drawRoundedRect(QRectF(-48, -12, 96, 12), 4, 4); p.drawLine(-35, 0, -38, 30); p.drawLine(35, 0, 38, 30)
        elif kind == 'bed':
            p.setBrush(QColor('#e4c99b')); p.drawRoundedRect(QRectF(-58, -28, 116, 55), 8, 8); p.setBrush(fabric); p.drawRoundedRect(QRectF(-54, -24, 35, 22), 5, 5); p.drawLine(-55, 27, -55, 36); p.drawLine(55, 27, 55, 36)
        elif kind == 'lamp':
            p.drawLine(0, -5, 0, 35); p.drawLine(-15, 35, 15, 35); p.setBrush(QColor('#e6b45e')); p.drawPolygon([QPointF(-20, -8), QPointF(20, -8), QPointF(12, -38), QPointF(-12, -38)])
        elif kind == 'plant':
            p.drawRect(QRectF(-16, 10, 32, 25)); p.setBrush(QColor('#4d9b69')); p.drawEllipse(QRectF(-30, -35, 28, 40)); p.drawEllipse(QRectF(0, -48, 30, 45)); p.drawEllipse(QRectF(-12, -25, 26, 38))
        elif kind == 'tree':
            p.drawRect(QRectF(-7, 0, 14, 42)); p.setBrush(QColor('#3d895d')); p.drawEllipse(QRectF(-35, -60, 70, 70)); p.drawEllipse(QRectF(-48, -35, 45, 48)); p.drawEllipse(QRectF(5, -35, 45, 48))
        elif kind == 'door':
            p.drawRect(QRectF(-25, -65, 50, 100)); p.setBrush(QColor('#e6b45e')); p.drawEllipse(QPointF(15, -12), 3, 3)
        elif kind == 'window':
            p.setBrush(QColor('#6da9c5')); p.drawRect(QRectF(-42, -32, 84, 64)); p.drawLine(0, -32, 0, 32); p.drawLine(-42, 0, 42, 0)
        elif kind == 'rectangle':
            p.setBrush(QColor(obj.get('color', '#4b8da8'))); p.drawRoundedRect(QRectF(-55, -35, 110, 70), 8, 8)
        elif kind == 'ellipse':
            p.setBrush(QColor(obj.get('color', '#4b8da8'))); p.drawEllipse(QRectF(-48, -38, 96, 76))
        elif kind == 'text':
            p.setPen(QPen(QColor(obj.get('color', '#f3f7fb'))))
            font = p.font(); font.setPointSize(max(8, int(obj.get('font_size', 22)))); font.setBold(True); p.setFont(font)
            p.drawText(QRectF(-100, -35, 200, 70), Qt.AlignmentFlag.AlignCenter, str(obj.get('text', 'Your text')))
        p.restore()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor(self.background))
        if self.background_image:
            background_pixmap = QPixmap(self.background_image)
            if not background_pixmap.isNull():
                p.drawPixmap(self.rect(), background_pixmap)
        p.setPen(QPen(QColor('#29384b'), 1))
        for x in range(0, self.width(), 40): p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 40): p.drawLine(0, y, self.width(), y)
        for index, obj in enumerate(self.objects):
            self.paint_prop(p, obj)
            if index == self.selected_prop:
                p.save(); p.setPen(QPen(QColor('#7bdcff'), 1, Qt.PenStyle.DashLine)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRect(obj['x'] - 76 * obj.get('scale', 1), obj['y'] - 76 * obj.get('scale', 1), 152 * obj.get('scale', 1), 152 * obj.get('scale', 1)); p.restore()
        if self.actor is not None:
            from rig2d.core import Transform
            actor_pose = {}
            for name, delta in self.actor_pose.items():
                rest = self.actor.rig.bones[name].rest
                actor_pose[name] = Transform(rest.x + delta[0], rest.y + delta[1], rest.rotation + math.radians(delta[2]), rest.sx, rest.sy)
            source_size = self.actor.parts[0].texture.size
            frame = self.actor.render(actor_pose, source_size, quality=1, safe=True)
            buffer = io.BytesIO()
            frame.save(buffer, format='PNG')
            image = QImage.fromData(buffer.getvalue(), 'PNG')
            pixmap = QPixmap.fromImage(image).scaled(max(1, int(self.width() * 0.62)), max(1, int(self.height() * 0.88)), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            p.drawPixmap((self.width() - pixmap.width()) // 2, (self.height() - pixmap.height()) // 2, pixmap)
        else:
            p.setPen(QPen(QColor('#e9ba78'), 9))
            for key, values in self.pose.items():
                a = self.origin(key)
                angle = math.radians(values[2])
                b = a + QPointF(math.sin(angle) * LENGTH.get(key, 0), math.cos(angle) * LENGTH.get(key, 0))
                if key == 'head':
                    p.setBrush(QColor('#e9ba78')); p.drawEllipse(a, 23, 23)
                else: p.drawLine(a, b)
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#55c8ff')); p.drawEllipse(a, 5, 5); p.setPen(QPen(QColor('#e9ba78'), 9))
    
    def _actor_canvas_mapping(self):
        source_width, source_height = self.actor.parts[0].texture.size
        target_width = max(1, int(self.width() * 0.62))
        target_height = max(1, int(self.height() * 0.88))
        scale = min(target_width / source_width, target_height / source_height)
        draw_width = max(1, round(source_width * scale))
        draw_height = max(1, round(source_height * scale))
        offset = QPointF((self.width() - draw_width) / 2, (self.height() - draw_height) / 2)
        return draw_width / source_width, draw_height / source_height, offset

    def _actor_world_transforms(self):
        from rig2d.core import Transform
        transforms = {}
        for name, bone in self.actor.rig.bones.items():
            delta = self.actor_pose.get(name, [0, 0, 0])
            transforms[name] = Transform(
                bone.rest.x + delta[0], bone.rest.y + delta[1],
                bone.rest.rotation + math.radians(delta[2]),
                bone.rest.sx, bone.rest.sy,
            )
        return self.actor.rig.world(transforms)

    def actor_bone_screen_position(self, name, world=None):
        from rig2d.core import apply
        world = world if world is not None else self._actor_world_transforms()
        scale_x, scale_y, offset = self._actor_canvas_mapping()
        x, y = apply(world[name], (0, 0))
        return QPointF(offset.x() + x * scale_x, offset.y() + y * scale_y)

    def mousePressEvent(self, event):
        pos = event.position()
        if self.tool == 'rig':
            self.drag_actor = False
            if self.actor is not None and self.actor.parts:
                world = self._actor_world_transforms()
                nearest = None
                nearest_distance = 24.0
                for key in self.actor.rig.order:
                    pivot = self.actor_bone_screen_position(key, world)
                    distance = (pivot - pos).manhattanLength()
                    if distance < nearest_distance:
                        nearest, nearest_distance = key, distance
                if nearest is not None:
                    self.drag = nearest
                    self.drag_actor = True
                    return
            else:
                for key in self.pose:
                    if (self.origin(key) - pos).manhattanLength() < 24:
                        self.drag = key
                        return
            self.drag = None
            return
        for index in range(len(self.objects) - 1, -1, -1):
            obj = self.objects[index]
            if abs(pos.x() - obj['x']) < 75 * obj.get('scale', 1) and abs(pos.y() - obj['y']) < 75 * obj.get('scale', 1):
                self.object_drag = index
                self.selected_prop = index
                self.prop_selected.emit(index)
                self.drag_offset = pos - QPointF(obj['x'], obj['y'])
                self.update()
                return
        self.selected_prop = -1
        self.prop_selected.emit(-1)
        self.update()
        return
    def mouseMoveEvent(self, event):
        if self.object_drag is not None:
            obj = self.objects[self.object_drag]
            pos = event.position() - self.drag_offset
            obj['x'], obj['y'] = pos.x(), pos.y()
            self.update()
            self.scene_changed.emit()
        elif self.drag and self.drag_actor and self.actor is not None:
            world = self._actor_world_transforms()
            pivot = self.actor_bone_screen_position(self.drag, world)
            delta = event.position() - pivot
            if delta.manhattanLength() < 3:
                return
            parent = self.actor.rig.bones[self.drag].parent
            parent_angle = math.atan2(world[parent][3], world[parent][0]) if parent else 0.0
            rest_angle = self.actor.rig.bones[self.drag].rest.rotation
            self.actor_pose.setdefault(self.drag, [0, 0, 0])[2] = math.degrees(
                math.atan2(delta.y(), delta.x()) - parent_angle - rest_angle
            )
            self.update()
            self.pose_changed.emit()
        elif self.drag:
            delta = event.position() - self.origin(self.drag)
            self.pose[self.drag][2] = math.degrees(math.atan2(delta.x(), delta.y()))
            self.update()
            self.pose_changed.emit()

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.drag_actor = False
        self.object_drag = None

class Editor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project_path = ""
        self.is_dirty = False
        self._loading_project = False
        from rig2d.studio_workspace import SceneCatalog
        self.scene_catalog = SceneCatalog()
        self.setWindowTitle("What If Studio — 2D Animation")
        self.resize(1440, 940)
        self.keys = {}
        self.scene_keys = {}
        self.scene_poses = {}
        self.scene_objects = {}
        self.scene_backgrounds = {}
        self.scene_background_images = {}
        self.scene_actor_poses = {}
        self.rigged_character_path = ''
        from rig2d.addon_runtime import Runtime
        from rig2d.addon_discovery import install
        from rig2d.render_manager import RenderEngineManager
        self.addon_runtime = Runtime()
        self.addon_startup_errors = []
        try:
            install(self.addon_runtime, Path(__file__).resolve().parent / "addons")
            for addon_name in self.addon_runtime.order():
                try:
                    self.addon_runtime.enable(addon_name)
                except Exception as exc:
                    self.addon_startup_errors.append(f"{addon_name}: {exc}")
        except Exception as exc:
            self.addon_startup_errors.append(str(exc))
        self.render_engine_manager = RenderEngineManager(
            self.addon_runtime.contributions,
            self.create_builtin_render_engine,
            selected_id="pro-render.engine",
        )
        self.render_engine = self.render_engine_manager.current()
        self.active_render_engine_id = self.render_engine_manager.active_id or ""
        self.active_scene = 0
        self.frame_count = 240
        self.fps = 24
        self.setStyleSheet("""
            QMainWindow, QWidget { background:#0b111b; color:#e7edf7; font-size:13px; }
            QGroupBox { border:1px solid #29384b; border-radius:12px; margin-top:12px; padding:12px; font-weight:600; background:#111b29; }
            QGroupBox::title { subcontrol-origin:margin; left:12px; padding:0 6px; color:#8bdcff; }
            QPushButton { background:#1d2b3d; color:#edf4ff; border:1px solid #354a63; border-radius:8px; padding:8px 12px; }
            QPushButton:hover { background:#2b4662; border-color:#79d8ff; }
            QPushButton:pressed { background:#3a5b7a; }
            QLineEdit, QTextEdit, QComboBox { background:#0d1724; color:#f3f7fb; border:1px solid #31445b; border-radius:7px; padding:8px; selection-background-color:#6255d9; }
            QSlider::groove:horizontal { height:6px; background:#2c3d52; border-radius:3px; }
            QSlider::handle:horizontal { background:#7bdcff; width:15px; margin:-5px 0; border-radius:7px; }
            QScrollArea { border:0; background:transparent; }
            QLabel#muted { color:#8192a8; }
        """)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(12)

        header = QHBoxLayout()
        brand = QLabel("✦  WHAT IF STUDIO")
        brand.setStyleSheet("font-size:20px;font-weight:800;letter-spacing:2px;color:#f5f8ff;")
        subtitle = QLabel("2D ANIMATION WORKSPACE  /  UNTITLED EPISODE")
        subtitle.setObjectName("muted")
        header.addWidget(brand)
        header.addSpacing(14)
        header.addWidget(subtitle)
        header.addStretch(1)
        self.save_state = QLabel("●  WORKSPACE READY")
        self.save_state.setStyleSheet("color:#79dfb0;font-weight:600;")
        header.addWidget(self.save_state)
        settings_btn = QPushButton("⚙ Settings")
        settings_btn.clicked.connect(self.show_settings)
        header.addWidget(settings_btn)
        export_btn = QPushButton("Export episode  ↗")
        export_btn.setStyleSheet("QPushButton{background:#6555d9;border:0;font-weight:700;padding:9px 16px;} QPushButton:hover{background:#7969ed;}")
        export_btn.clicked.connect(self.ai_render_episode)
        header.addWidget(export_btn)
        layout.addLayout(header)

        toolbar = QHBoxLayout()
        for title, action in [("Select", lambda: self.set_stage_tool("select")),
                              ("Rig", lambda: self.set_stage_tool("rig")),
                              ("Import image", self.import_prop_image),
                              ("◆ Keyframe", self.key),
                              ("▶ / Pause", self.play),
                              ("Open project", self.load),
                              ("Save project", self.save)]:
            button = QPushButton(title)
            button.clicked.connect(action)
            toolbar.addWidget(button)
        toolbar.addStretch(1)
        self.scene_select = QComboBox()
        self.scene_select.addItems(list(self.scene_catalog.names))
        self.scene_select.currentIndexChanged.connect(self.change_scene)
        toolbar.addWidget(QLabel("SCENE"))
        toolbar.addWidget(self.scene_select)
        for label, action in (("＋ New", self.add_scene), ("Duplicate", self.duplicate_scene), ("Rename", self.rename_scene), ("Delete", self.delete_scene)):
            scene_button = QPushButton(label)
            scene_button.clicked.connect(action)
            toolbar.addWidget(scene_button)
        self._install_shortcuts()
        self._update_window_title()
        layout.addLayout(toolbar)

        workspace = QSplitter(Qt.Orientation.Horizontal)
        workspace.setChildrenCollapsible(False)
        self.stage = Stage()
        self.stage.pose_changed.connect(self._on_pose_changed)
        self.stage.scene_changed.connect(self._mark_dirty)
        self.stage.setMinimumSize(500, 360)
        workspace.addWidget(self.stage)
        inspector_tabs = QTabWidget()
        inspector_tabs.setMinimumWidth(330)
        inspector_tabs.setMaximumWidth(470)

        scene_scroll = QScrollArea()
        scene_scroll.setWidgetResizable(True)
        scene_panel = QWidget()
        scene_layout = QVBoxLayout(scene_panel)
        scene_layout.setContentsMargins(6, 6, 6, 6)
        self.build_prop_panel(scene_layout)
        scene_scroll.setWidget(scene_panel)
        inspector_tabs.addTab(scene_scroll, "Scene & Rig")

        ai_scroll = QScrollArea()
        ai_scroll.setWidgetResizable(True)
        ai_panel = QWidget()
        ai_layout = QVBoxLayout(ai_panel)
        ai_layout.setContentsMargins(6, 6, 6, 6)
        self.build_ai_panel(ai_layout)
        ai_scroll.setWidget(ai_panel)
        inspector_tabs.addTab(ai_scroll, "AI & Export")

        addon_scroll = QScrollArea()
        addon_scroll.setWidgetResizable(True)
        addon_panel = QWidget()
        addon_layout = QVBoxLayout(addon_panel)
        addon_layout.setContentsMargins(6, 6, 6, 6)
        self.mount_addon_contributions(addon_layout)
        if addon_layout.count() == 0:
            empty_addons = QLabel("No addon panels or tools are currently registered.")
            empty_addons.setWordWrap(True)
            addon_layout.addWidget(empty_addons)
        addon_layout.addStretch(1)
        addon_scroll.setWidget(addon_panel)
        inspector_tabs.addTab(addon_scroll, "Add-ons")

        workspace.addWidget(inspector_tabs)
        workspace.setStretchFactor(0, 1)
        workspace.setStretchFactor(1, 0)
        workspace.setSizes([1000, 390])
        layout.addWidget(workspace, 1)

        timeline = QGroupBox("ANIMATION TIMELINE")
        timeline_layout = QVBoxLayout(timeline)
        timeline_header = QHBoxLayout()
        self.status = QLabel("Frame 0 / 240  ·  24 FPS")
        self.status.setObjectName("muted")
        timeline_header.addWidget(self.status)
        timeline_header.addStretch(1)
        add_key_btn = QPushButton("◆ Add keyframe")
        add_key_btn.clicked.connect(self.key)
        timeline_header.addWidget(add_key_btn)
        delete_key_btn = QPushButton("Delete key at frame")
        delete_key_btn.clicked.connect(self.delete_key)
        timeline_header.addWidget(delete_key_btn)
        timeline_layout.addLayout(timeline_header)
        track_controls = QHBoxLayout()
        self.track_choice = QComboBox()
        self.track_choice.addItems(list(DEFAULT.keys()))
        track_controls.addWidget(QLabel("Rig track"))
        track_controls.addWidget(self.track_choice)
        add_track_btn = QPushButton("＋ Show track")
        add_track_btn.clicked.connect(self.add_timeline_track)
        track_controls.addWidget(add_track_btn)
        track_controls.addStretch(1)
        timeline_layout.addLayout(track_controls)
        self.track_list = QVBoxLayout()
        self.track_list.setSpacing(5)
        self.visible_tracks = list(DEFAULT.keys())
        timeline_layout.addLayout(self.track_list)
        self._refresh_timeline_tracks()
        frame_row = QHBoxLayout()
        frame_row.addWidget(QLabel("00:00"))
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 240)
        self.slider.valueChanged.connect(self.seek)
        frame_row.addWidget(self.slider, 1)
        self.frame_label = QLabel("00:01")
        frame_row.addWidget(self.frame_label)
        timeline_layout.addLayout(frame_row)
        layout.addWidget(timeline)
        self.statusBar().showMessage("Ready — select a scene or start animating")
    

    def _scene_state_maps(self):
        return {
            "keys": self.scene_keys,
            "poses": self.scene_poses,
            "objects": self.scene_objects,
            "backgrounds": self.scene_backgrounds,
            "background_images": self.scene_background_images,
            "actor_poses": self.scene_actor_poses,
        }

    def _store_active_scene(self):
        scene_id = str(self.active_scene)
        self.scene_keys[scene_id] = self.keys
        self.scene_poses[scene_id] = {k: list(v) for k, v in self.stage.pose.items()}
        self.scene_objects[scene_id] = [dict(obj) for obj in self.stage.objects]
        self.scene_backgrounds[scene_id] = self.stage.background
        self.scene_background_images[scene_id] = self.stage.background_image
        if self.stage.actor is not None and self.stage.actor_pose:
            self.scene_actor_poses.setdefault(scene_id, {})[self.slider.value()] = {
                k: list(v) for k, v in self.stage.actor_pose.items()
            }

    def _load_scene_state(self, index):
        self.active_scene = index
        scene_id = str(index)
        self.keys = self.scene_keys.get(scene_id, {})
        self.stage.pose = {k: list(v) for k, v in self.scene_poses.get(scene_id, DEFAULT).items()}
        self.stage.objects = [dict(obj) for obj in self.scene_objects.get(scene_id, [])]
        self.stage.background = self.scene_backgrounds.get(scene_id, "#263448")
        self.stage.background_image = self.scene_background_images.get(scene_id, "")
        actor_keys = self.scene_actor_poses.get(scene_id, {})
        self.stage.actor_pose = {k: list(v) for k, v in actor_keys.get(0, {}).items()} if actor_keys else {}
        self.stage.selected_prop = -1
        self.sync_prop_controls(-1)
        if hasattr(self, "background_choice"):
            bg_index = self.background_choice.findData(self.stage.background)
            self.background_choice.blockSignals(True)
            self.background_choice.setCurrentIndex(max(0, bg_index))
            self.background_choice.blockSignals(False)
        self.stage.update()
        self.slider.setValue(0)
        self.seek(0)
        self._refresh_timeline_tracks()

    def _rebuild_scene_selector(self, active_index):
        self.scene_select.blockSignals(True)
        self.scene_select.clear()
        self.scene_select.addItems(list(self.scene_catalog.names))
        self.scene_select.setCurrentIndex(active_index)
        self.scene_select.blockSignals(False)

    def add_scene(self):
        self._store_active_scene()
        index = self.scene_catalog.add()
        self._rebuild_scene_selector(index)
        self._load_scene_state(index)
        self._mark_dirty()
        self.statusBar().showMessage("New scene added", 2500)

    def duplicate_scene(self):
        self._store_active_scene()
        index = self.scene_catalog.duplicate(self.active_scene, self._scene_state_maps())
        self._rebuild_scene_selector(index)
        self._load_scene_state(index)
        self._mark_dirty()
        self.statusBar().showMessage("Scene duplicated with its animation and props", 3000)

    def rename_scene(self):
        index = self.active_scene
        name, accepted = QInputDialog.getText(self, "Rename scene", "Scene name:", text=self.scene_catalog.names[index])
        if not accepted:
            return
        try:
            clean_name = self.scene_catalog.rename(index, name)
        except (TypeError, ValueError, IndexError) as exc:
            QMessageBox.warning(self, "Invalid scene name", str(exc))
            return
        self._rebuild_scene_selector(index)
        self._mark_dirty()
        self.statusBar().showMessage("Scene renamed to " + clean_name, 2500)

    def delete_scene(self):
        if len(self.scene_catalog.names) == 1:
            QMessageBox.warning(self, "Cannot delete scene", "A project must contain at least one scene.")
            return
        answer = QMessageBox.question(
            self, "Delete scene",
            "Delete '" + self.scene_catalog.names[self.active_scene] + "' and its contents?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        self._store_active_scene()
        self.scene_catalog.remove(self.active_scene, self._scene_state_maps())
        target = min(self.active_scene, len(self.scene_catalog.names) - 1)
        self._rebuild_scene_selector(target)
        self._load_scene_state(target)
        self._mark_dirty()
        self.statusBar().showMessage("Scene deleted", 2500)

    def _mark_dirty(self, *_):
        if self._loading_project:
            return
        self.is_dirty = True
        self._update_window_title()

    def _update_window_title(self):
        project_name = Path(self.project_path).name if self.project_path else "Untitled"
        marker = " •" if self.is_dirty else ""
        self.setWindowTitle(f"What If Studio — {project_name}{marker}")
        if hasattr(self, "save_state"):
            state = "UNSAVED CHANGES" if self.is_dirty else ("PROJECT SAVED" if self.project_path else "WORKSPACE READY")
            self.save_state.setText("●  " + state)

    def _on_pose_changed(self):
        self.sync_rig_controls()
        self._mark_dirty()

    def _install_shortcuts(self):
        shortcuts = (
            ("Ctrl+S", self.save),
            ("Ctrl+Shift+S", lambda: self.save(save_as=True)),
            ("Ctrl+O", self.load),
            ("K", self._shortcut_keyframe),
            ("Space", self._shortcut_play),
            ("Delete", self._shortcut_delete),
        )
        self._shortcuts = []
        for sequence, callback in shortcuts:
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(callback)
            self._shortcuts.append(shortcut)

    def _shortcut_is_editing_text(self):
        from PySide6.QtWidgets import QApplication, QComboBox
        focus = QApplication.focusWidget()
        return isinstance(focus, (QLineEdit, QTextEdit, QComboBox))

    def _shortcut_keyframe(self):
        if not self._shortcut_is_editing_text():
            self.key()

    def _shortcut_play(self):
        if not self._shortcut_is_editing_text():
            self.play()

    def _shortcut_delete(self):
        if not self._shortcut_is_editing_text():
            self.delete_selected_prop()

    def _confirm_discard_changes(self):
        if not self.is_dirty:
            return True
        answer = QMessageBox.question(
            self, "Unsaved changes",
            "Save changes to the current project before continuing?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if answer == QMessageBox.StandardButton.Save:
            return bool(self.save())
        return answer == QMessageBox.StandardButton.Discard

    def closeEvent(self, event):
        if self._confirm_discard_changes():
            event.accept()
        else:
            event.ignore()

    def set_stage_tool(self, tool):
        self.stage.tool = tool
        self.statusBar().showMessage('Tool: ' + tool.title(), 2500)

    def tool_status(self, message):
        self.statusBar().showMessage(message, 2500)

    def show_settings(self):
        QMessageBox.information(self, "Workspace settings",
            "Canvas: 1920 × 1080\nFrame rate: 24 FPS\nAI providers: OpenAI / Gemini\nAPI keys are read from environment variables.")

    def change_scene(self, index):
        if not 0 <= index < len(self.scene_catalog.names):
            return
        self._store_active_scene()
        self._load_scene_state(index)
        self.statusBar().showMessage(f"Scene {index + 1} selected", 2500)


    def _refresh_actor_timeline_tracks(self):
        names = list(self.stage.actor.rig.order) if self.stage.actor is not None else list(DEFAULT.keys())
        self.visible_tracks = names
        if hasattr(self, "track_choice"):
            current = self.track_choice.currentText()
            self.track_choice.blockSignals(True)
            self.track_choice.clear()
            self.track_choice.addItems(names)
            if current in names:
                self.track_choice.setCurrentText(current)
            self.track_choice.blockSignals(False)
        if hasattr(self, "track_list"):
            self._refresh_timeline_tracks()

    def add_timeline_track(self):
        joint = self.track_choice.currentText()
        if joint not in self.visible_tracks:
            self.visible_tracks.append(joint)
            self._refresh_timeline_tracks()

    def _refresh_timeline_tracks(self):
        while self.track_list.count():
            item = self.track_list.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        colors = ["#9b87ff", "#ef85b5", "#68bce8", "#36c99a", "#e6b45e", "#8bdcff"]
        for index, joint in enumerate(self.visible_tracks):
            row_widget = QWidget()
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(0, 0, 0, 0)
            label = QLabel(joint.replace("_", " ").title())
            label.setMinimumWidth(125)
            label.setStyleSheet("color:" + colors[index % len(colors)] + ";")
            row.addWidget(label)
            frames = {frame for frame, pose in self.keys.items() if joint in pose}
            actor_keys = self.scene_actor_poses.get(str(self.active_scene), {})
            frames.update(frame for frame, pose in actor_keys.items() if joint in pose)
            frames = sorted(frames)
            if frames:
                for frame in frames:
                    marker = QPushButton("◆ " + str(frame))
                    marker.setMaximumWidth(76)
                    marker.setStyleSheet("QPushButton{padding:3px 6px;}")
                    marker.clicked.connect(lambda checked=False, target=frame: self.slider.setValue(target))
                    row.addWidget(marker)
            else:
                empty = QLabel("— no keyframes —")
                empty.setStyleSheet("color:#64758a;")
                row.addWidget(empty)
            row.addStretch(1)
            self.track_list.addWidget(row_widget)
    def delete_key(self):
        frame = self.slider.value()
        actor_keys = self.scene_actor_poses.get(str(self.active_scene), {})
        has_pose_key = frame in self.keys
        has_actor_key = frame in actor_keys
        if not has_pose_key and not has_actor_key:
            self.statusBar().showMessage("No keyframe at the current frame", 2500)
            return
        if has_pose_key:
            del self.keys[frame]
        if has_actor_key:
            del actor_keys[frame]
        self.scene_keys[str(self.active_scene)] = self.keys
        self._refresh_timeline_tracks()
        self.seek(frame)
        self._mark_dirty()
        self.statusBar().showMessage(f"Keyframe deleted at frame {frame}", 2500)

    def build_prop_panel(self, parent):
        group = QGroupBox('SCENE LIBRARY — Furniture & Objects')
        box = QVBoxLayout(group)
        info = QLabel('أضف الأثاث والديكور، ثم حدّد العنصر لتعديل حجمه ودورانه وترتيبه.')
        info.setWordWrap(True)
        box.addWidget(info)
        import_prop_btn = QPushButton('Import image as object…')
        import_prop_btn.clicked.connect(self.import_prop_image)
        box.addWidget(import_prop_btn)
        import_bg_btn = QPushButton('Set background image…')
        import_bg_btn.clicked.connect(self.import_background_image)
        box.addWidget(import_bg_btn)
        for index, (label, kind) in enumerate([('Sofa', 'sofa'), ('Chair', 'chair'), ('Table', 'table'), ('Bed', 'bed'), ('Lamp', 'lamp'), ('Plant', 'plant'), ('Tree', 'tree'), ('Door', 'door'), ('Window', 'window'), ('Rectangle', 'rectangle'), ('Ellipse', 'ellipse'), ('Text', 'text')]):
            if index % 3 == 0:
                row = QHBoxLayout()
                box.addLayout(row)
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, item=kind: self.stage.add_prop(item))
            row.addWidget(button)
        self.object_text = QLineEdit()
        self.object_text.setPlaceholderText('Text object content')
        self.object_text.setText('Your text')
        self.object_text.editingFinished.connect(self.update_selected_prop_text)
        box.addWidget(QLabel('Selected text content'))
        box.addWidget(self.object_text)
        self.prop_list = QListWidget()
        self.prop_list.setMaximumHeight(120)
        self.prop_list.currentRowChanged.connect(self.select_prop_from_list)
        box.addWidget(QLabel('Objects in this scene'))
        box.addWidget(self.prop_list)
        self.prop_scale = QSlider(Qt.Orientation.Horizontal)
        self.prop_scale.setRange(25, 250)
        self.prop_scale.setValue(100)
        self.prop_scale.valueChanged.connect(self.update_selected_prop_scale)
        box.addWidget(QLabel('Scale'))
        box.addWidget(self.prop_scale)
        self.prop_rotation = QSlider(Qt.Orientation.Horizontal)
        self.prop_rotation.setRange(-180, 180)
        self.prop_rotation.valueChanged.connect(self.update_selected_prop_rotation)
        box.addWidget(QLabel('Rotation'))
        box.addWidget(self.prop_rotation)
        actions = QHBoxLayout()
        for label, delta in [('Send backward', -1), ('Bring forward', 1)]:
            btn = QPushButton(label)
            btn.clicked.connect(lambda checked=False, step=delta: self.reorder_selected_prop(step))
            actions.addWidget(btn)
        delete_btn = QPushButton('Delete object')
        delete_btn.clicked.connect(self.delete_selected_prop)
        actions.addWidget(delete_btn)
        box.addLayout(actions)
        self.background_choice = QComboBox()
        self.background_choice.addItem('Night studio', '#263448')
        self.background_choice.addItem('Warm room', '#8a7564')
        self.background_choice.addItem('Sky blue', '#91b8ce')
        self.background_choice.addItem('Forest green', '#48634f')
        self.background_choice.addItem('Paper white', '#e7e1d4')
        self.background_choice.currentIndexChanged.connect(self.change_background)
        box.addWidget(QLabel('Scene background'))
        box.addWidget(self.background_choice)
        parent.addWidget(group)
        duplicate_btn = QPushButton('Duplicate selected')
        duplicate_btn.clicked.connect(self.duplicate_selected_prop)
        box.addWidget(duplicate_btn)
        self.stage.prop_selected.connect(self.sync_prop_controls)
        self.refresh_prop_list()

        rig_group = QGroupBox('LOCAL BONE RIG — Joint controls')
        rig_box = QVBoxLayout(rig_group)
        self.rig_note = QLabel('حمّل شخصية متعددة الطبقات للتحكم بعظامها، أو استخدم الهيكل التجريبي.')
        rig_note = self.rig_note
        rig_note.setWordWrap(True)
        rig_box.addWidget(rig_note)
        self.rig_joint = QComboBox()
        self.rig_joint.addItems(list(DEFAULT.keys()))
        self.rig_joint.currentTextChanged.connect(self.sync_rig_controls)
        rig_box.addWidget(QLabel('Bone / joint'))
        rig_box.addWidget(self.rig_joint)
        self.rig_x = QSlider(Qt.Orientation.Horizontal)
        self.rig_x.setRange(-180, 180)
        self.rig_y = QSlider(Qt.Orientation.Horizontal)
        self.rig_y.setRange(-180, 180)
        self.rig_angle = QSlider(Qt.Orientation.Horizontal)
        self.rig_angle.setRange(-180, 180)
        for label, slider in [('Position X', self.rig_x), ('Position Y', self.rig_y), ('Rotation', self.rig_angle)]:
            rig_box.addWidget(QLabel(label))
            rig_box.addWidget(slider)
        self.rig_x.valueChanged.connect(lambda value: self.update_rig_joint(0, value))
        self.rig_y.valueChanged.connect(lambda value: self.update_rig_joint(1, value))
        self.rig_angle.valueChanged.connect(lambda value: self.update_rig_joint(2, value))
        parent.addWidget(rig_group)
        load_actor_btn = QPushButton('Load layered character (.json)…')
        load_actor_btn.clicked.connect(self.load_rigged_character)
        rig_box.addWidget(load_actor_btn)
        self.sync_rig_controls()

    def sync_rig_controls(self, *_):
        if not hasattr(self, 'rig_joint'):
            return
        joint = self.rig_joint.currentText()
        values = self.stage.actor_pose.get(joint, [0, 0, 0]) if self.stage.actor is not None and joint in self.stage.actor.rig.bones else self.stage.pose.get(joint, [0, 0, 0])
        for slider, value in zip((self.rig_x, self.rig_y, self.rig_angle), values):
            slider.blockSignals(True)
            slider.setValue(round(value))
            slider.blockSignals(False)

    def update_rig_joint(self, axis, value):
        joint = self.rig_joint.currentText()
        if self.stage.actor is not None and joint in self.stage.actor.rig.bones:
            self.stage.actor_pose.setdefault(joint, [0, 0, 0])[axis] = value
        elif joint in self.stage.pose:
            self.stage.pose[joint][axis] = value
        self.stage.update()
        self._mark_dirty()

    def load_rigged_character(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Load layered Rig2D character', '', 'Character JSON (*.json)')
        if not path:
            return
        try:
            from rig2d.character import load_character
            actor = load_character(path)
            if not actor.parts:
                raise ValueError('Character has no drawable layers')
            self.stage.actor = actor
            self.stage.actor_path = str(Path(path).resolve())
            self.stage.actor_pose = {}
            self.rigged_character_path = self.stage.actor_path
            self.rig_joint.blockSignals(True)
            self.rig_joint.clear()
            self.rig_joint.addItems(list(actor.rig.order))
            self.rig_joint.setCurrentText('head' if 'head' in actor.rig.bones else actor.rig.order[0])
            self.rig_joint.blockSignals(False)
            self.rig_note.setText('شخصية محمّلة: ' + str(len(actor.parts)) + ' طبقة / ' + str(len(actor.rig.bones)) + ' عظمة. أضف Keyframe لحفظ الحركة.')
            self._refresh_actor_timeline_tracks()
            self.sync_rig_controls()
            self.stage.update()
            self._mark_dirty()
            self.statusBar().showMessage('Layered character loaded', 3500)
        except Exception as exc:
            QMessageBox.critical(self, 'Character load failed', str(exc))

    def import_prop_image(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Import scene object image', '', 'Images (*.png *.jpg *.jpeg *.webp)')
        if path: self.stage.add_image_prop(path)

    def import_background_image(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Choose scene background', '', 'Images (*.png *.jpg *.jpeg *.webp)')
        if path:
            self.stage.background_image = path
            self.stage.update()
            self._mark_dirty()

    def refresh_prop_list(self):
        if not hasattr(self, 'prop_list'): return
        self.prop_list.blockSignals(True)
        self.prop_list.clear()
        for index, obj in enumerate(self.stage.objects):
            self.prop_list.addItem(f"{index + 1:02d} · {obj.get('kind', 'object').title()}")
        self.prop_list.setCurrentRow(self.stage.selected_prop)
        self.prop_list.blockSignals(False)

    def sync_prop_controls(self, index):
        self.refresh_prop_list()
        if 0 <= index < len(self.stage.objects):
            obj = self.stage.objects[index]
            self.object_text.blockSignals(True)
            self.object_text.setText(str(obj.get('text', '')) if obj.get('kind') == 'text' else '')
            self.object_text.setEnabled(obj.get('kind') == 'text')
            self.object_text.blockSignals(False)
            self.prop_scale.blockSignals(True); self.prop_scale.setValue(round(obj.get('scale', 1) * 100)); self.prop_scale.blockSignals(False)
            self.prop_rotation.blockSignals(True); self.prop_rotation.setValue(round(obj.get('rotation', 0))); self.prop_rotation.blockSignals(False)

    def select_prop_from_list(self, index):
        self.stage.selected_prop = index
        self.stage.update()
        self.sync_prop_controls(index)

    def update_selected_prop_text(self):
        index = self.stage.selected_prop
        if 0 <= index < len(self.stage.objects) and self.stage.objects[index].get('kind') == 'text':
            self.stage.objects[index]['text'] = self.object_text.text()
            self.stage.update()
            self._mark_dirty()
            self.refresh_prop_list()

    def update_selected_prop_scale(self, value):
        index = self.stage.selected_prop
        if 0 <= index < len(self.stage.objects):
            self.stage.objects[index]['scale'] = value / 100
            self.stage.update()
            self._mark_dirty()

    def update_selected_prop_rotation(self, value):
        index = self.stage.selected_prop
        if 0 <= index < len(self.stage.objects):
            self.stage.objects[index]['rotation'] = value
            self.stage.update()
            self._mark_dirty()

    def reorder_selected_prop(self, step):
        index = self.stage.selected_prop
        target = index + step
        if 0 <= index < len(self.stage.objects) and 0 <= target < len(self.stage.objects):
            self.stage.objects[index], self.stage.objects[target] = self.stage.objects[target], self.stage.objects[index]
            self.stage.selected_prop = target
            self.refresh_prop_list(); self.stage.update()
            self._mark_dirty()

    def duplicate_selected_prop(self):
        index = self.stage.selected_prop
        if 0 <= index < len(self.stage.objects):
            copied = dict(self.stage.objects[index])
            copied['x'] = copied.get('x', 0) + 24
            copied['y'] = copied.get('y', 0) + 24
            self.stage.objects.insert(index + 1, copied)
            self.stage.selected_prop = index + 1
            self.sync_prop_controls(self.stage.selected_prop)
            self.stage.update()
            self._mark_dirty()

    def delete_selected_prop(self):
        index = self.stage.selected_prop
        if 0 <= index < len(self.stage.objects):
            self.stage.objects.pop(index)
            self.stage.selected_prop = min(index, len(self.stage.objects) - 1)
            self.sync_prop_controls(self.stage.selected_prop)
            self.stage.update()
            self._mark_dirty()

    def change_background(self, index):
        self.stage.background = self.background_choice.itemData(index)
        self.stage.update()
        self._mark_dirty()

    def build_ai_panel(self, parent):
        render_group = QGroupBox("Pro Render — Direct2D / Direct3D 11 · MAX QUALITY")
        render_layout = QVBoxLayout(render_group)
        self.render_backend_status = QLabel()
        self.refresh_render_backend_status()
        render_layout.addWidget(self.render_backend_status)
        render_layout.addWidget(QLabel("Rendering engine"))
        self.render_engine_choice = QComboBox()
        self.render_engine_choice.addItem("Built-in fallback", "")
        for item in self.addon_runtime.contributions.snapshot("render.engine"):
            self.render_engine_choice.addItem(item.contribution.title, item.id)
        selected = self.render_engine_choice.findData(self.active_render_engine_id)
        self.render_engine_choice.setCurrentIndex(max(0, selected))
        self.render_engine_choice.currentIndexChanged.connect(self.select_render_engine)
        render_layout.addWidget(self.render_engine_choice)
        quality_label = QLabel("Final export: Quality 4/4 · H.264 CRF 12 · Slow preset · High profile")
        quality_label.setWordWrap(True)
        quality_label.setStyleSheet("color:#79dfb0;font-weight:600;")
        render_layout.addWidget(quality_label)
        render_test_btn = QPushButton("Test specialized renderer")
        render_test_btn.clicked.connect(self.test_specialized_renderer)
        render_layout.addWidget(render_test_btn)
        parent.addWidget(render_group)

        group=QGroupBox("AI Studio — OpenAI / Gemini"); form=QFormLayout(group)
        self.provider=QComboBox(); self.provider.addItems(["openai","gemini"]); self.provider.setCurrentText(os.getenv("AI_PROVIDER","openai"))
        form.addRow("AI provider",self.provider)
        self.story=QTextEdit(); self.story.setPlaceholderText("اكتب القصة هنا لتحويلها إلى مشاهد...")
        self.story.setMaximumHeight(90); form.addRow("Story",self.story)
        self.environment=QLineEdit(); envrow=QHBoxLayout(); envrow.addWidget(self.environment)
        envbtn=QPushButton("Browse"); envbtn.clicked.connect(lambda:self.pick_file(self.environment,"Environment JSON (*.json)")); envrow.addWidget(envbtn)
        form.addRow("Environment manifest",envrow)
        self.character=QLineEdit(); charrow=QHBoxLayout(); charrow.addWidget(self.character)
        charbtn=QPushButton("Browse"); charbtn.clicked.connect(lambda:self.pick_file(self.character,"Character JSON (*.json)")); charrow.addWidget(charbtn)
        form.addRow("Character asset (relative to environment folder)",charrow)
        self.character_roster=QLineEdit(); rosterrow=QHBoxLayout(); rosterrow.addWidget(self.character_roster)
        rosterbtn=QPushButton("Browse roster JSON"); rosterbtn.clicked.connect(lambda:self.pick_file(self.character_roster,"JSON files (*.json)")); rosterrow.addWidget(rosterbtn)
        form.addRow("Character roster (name to asset / voice identity, optional)",rosterrow)
        storybtn=QPushButton("AI: Plan story into scenes"); storybtn.clicked.connect(self.ai_plan_story); form.addRow(storybtn)
        worldbtn=QPushButton("AI: Generate characters + environments"); worldbtn.clicked.connect(self.ai_generate_character_world); form.addRow(worldbtn)
        rigbtn=QPushButton("AI: Export Rig2D character reference"); rigbtn.clicked.connect(self.ai_export_rig_reference); form.addRow(rigbtn)
        sheetbtn=QPushButton("AI: Import character rig sheet image"); sheetbtn.clicked.connect(self.ai_import_rig_sheet); form.addRow(sheetbtn)
        directbtn=QPushButton("AI: Direct + animate from world package"); directbtn.clicked.connect(self.ai_direct_world); form.addRow(directbtn)
        self.image_prompt=QLineEdit(); self.image_prompt.setPlaceholderText("Describe an original 2D background or concept image")
        form.addRow("Image prompt",self.image_prompt)
        imagebtn=QPushButton("Generate image asset"); imagebtn.clicked.connect(self.ai_image); form.addRow(imagebtn)
        self.voice_text=QLineEdit(); self.voice_text.setPlaceholderText("Text for narration / dialogue")
        form.addRow("Voice text",self.voice_text)
        self.episode_minutes=QLineEdit("30"); self.episode_minutes.setMaximumWidth(72)
        form.addRow("Target episode length (minutes)",self.episode_minutes)
        self.tts_provider=QComboBox(); self.tts_provider.addItems(["both","openai","gemini"]); self.tts_provider.setCurrentText("both")
        form.addRow("Dialogue TTS provider",self.tts_provider)
        self.narration=QLineEdit(); narration_row=QHBoxLayout(); narration_row.addWidget(self.narration)
        narration_btn=QPushButton("Browse"); narration_btn.clicked.connect(lambda:self.pick_file(self.narration,"Audio (*.mp3 *.wav)")); narration_row.addWidget(narration_btn)
        form.addRow("Narration file for export (optional)",narration_row)
        voicebtn=QPushButton("Generate voice audio"); voicebtn.clicked.connect(self.ai_voice); form.addRow(voicebtn)
        renderbtn=QPushButton("AI: Render complete episode"); renderbtn.clicked.connect(self.ai_render_episode); form.addRow(renderbtn)
        self.ai_status=QLabel("Keys: OPENAI_API_KEY and GEMINI_API_KEY are read from environment variables.")
        form.addRow(self.ai_status); parent.addWidget(group)
    @staticmethod
    def create_builtin_render_engine():
        from rig2d.specialized_renderer import SpecializedRenderEngine
        return SpecializedRenderEngine()

    def select_render_engine(self, index):
        if not hasattr(self, "render_engine_choice"):
            return
        engine_id = self.render_engine_choice.itemData(index)
        try:
            engine = self.render_engine_manager.select(engine_id or None)
            self.render_engine = engine
            self.active_render_engine_id = self.render_engine_manager.active_id or ""
            self.refresh_render_backend_status()
            self.statusBar().showMessage(
                "Rendering engine: " + (self.render_engine_choice.currentText()), 3000
            )
        except Exception as exc:
            QMessageBox.warning(self, "Engine unavailable", str(exc))
            fallback_index = self.render_engine_choice.findData("")
            if fallback_index >= 0 and fallback_index != index:
                self.render_engine_choice.blockSignals(True)
                self.render_engine_choice.setCurrentIndex(fallback_index)
                self.render_engine_choice.blockSignals(False)
                self.render_engine = self.render_engine_manager.select(None)
                self.active_render_engine_id = ""

    def mount_addon_contributions(self, parent):
        from PySide6.QtWidgets import QWidget
        panels = self.addon_runtime.contributions.snapshot("ui.panel")
        for item in panels:
            try:
                widget = item.contribution.factory(parent)
                if not isinstance(widget, QWidget):
                    raise TypeError("panel factory must return QWidget")
                parent.addWidget(widget)
            except Exception as exc:
                self.addon_startup_errors.append(item.id + ": " + str(exc))
        actions = (
            self.addon_runtime.contributions.snapshot("ui.command")
            + self.addon_runtime.contributions.snapshot("tool")
        )
        if actions:
            group = QGroupBox("ADDON TOOLS & COMMANDS")
            action_layout = QVBoxLayout(group)
            for item in actions:
                button = QPushButton(item.contribution.title)
                button.clicked.connect(
                    lambda checked=False, contribution=item: self.run_addon_action(contribution)
                )
                action_layout.addWidget(button)
            parent.addWidget(group)

    def run_addon_action(self, item):
        from rig2d.addon_host import invoke_action
        try:
            result = invoke_action(item, self)
            if isinstance(result, str) and result:
                self.tool_status(result)
        except Exception as exc:
            QMessageBox.warning(self, "Addon action failed", str(exc))

    def refresh_render_backend_status(self):
        backend = self.render_engine.report()["backend"]
        native = "Native Direct2D/D3D11 available" if backend.get("hardware_available") else "CPU fallback active"
        detail = backend.get("detail", "")
        self.render_backend_status.setText(
            f"{native} · Scene playback/export: {backend.get('scene_frame_path', 'python-cpu')}\n{detail}"
        )

    def test_specialized_renderer(self):
        try:
            frame = self.render_engine_manager.render_primitives(
                (640, 360),
                [
                    {"type": "rect", "x": 48, "y": 48, "width": 220, "height": 120, "color": (45, 105, 165, 255)},
                    {"type": "ellipse", "x": 330, "y": 55, "width": 150, "height": 150, "color": (235, 155, 75, 230)},
                    {"type": "line", "x": 48, "y": 250, "width": 430, "height": 5, "color": (235, 240, 250, 255)},
                ],
            )
            raw = frame.tobytes("raw", "RGBA")
            image = QImage(raw, frame.width, frame.height, frame.width * 4, QImage.Format.Format_RGBA8888).copy()
            dialog = QMessageBox(self)
            dialog.setWindowTitle("Pro Render preview")
            dialog.setText("Renderer test completed. The image below was rendered through the Pro Render API.")
            dialog.setIconPixmap(QPixmap.fromImage(image))
            dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
            dialog.exec()
        except Exception as exc:
            QMessageBox.critical(self, "Pro Render failed", str(exc))
        finally:
            self.refresh_render_backend_status()

    def selected_provider(self): return self.provider.currentText()
    def pick_file(self, field, pattern):
        path,_=QFileDialog.getOpenFileName(self,"Select file","",pattern)
        if path: field.setText(path)
    def report(self, message):
        self.ai_status.setText(str(message))
        QMessageBox.information(self, "What If Studio", str(message))

    def run_ai(self, fn):
        if getattr(self, "_ai_thread", None) and self._ai_thread.isRunning():
            QMessageBox.warning(self, "What If Studio", "هناك عملية قيد التنفيذ بالفعل.")
            return
        self.ai_status.setText("جارٍ التنفيذ... يمكنك متابعة استخدام الواجهة.")
        self._ai_thread = QThread(self)
        self._ai_worker = TaskWorker(fn)
        self._ai_worker.moveToThread(self._ai_thread)
        self._ai_thread.started.connect(self._ai_worker.run)
        self._ai_worker.finished.connect(self._ai_done)
        self._ai_worker.failed.connect(self._ai_failed)
        self._ai_worker.finished.connect(self._ai_thread.quit)
        self._ai_worker.failed.connect(self._ai_thread.quit)
        self._ai_thread.finished.connect(self._ai_worker.deleteLater)
        self._ai_thread.finished.connect(self._ai_thread_finished)
        self._ai_thread.finished.connect(self._ai_thread.deleteLater)
        self._ai_thread.start()

    def _ai_thread_finished(self):
        self._ai_thread = None
        self._ai_worker = None

    def _ai_done(self, result):
        self.ai_status.setText("اكتملت العملية.")
        QMessageBox.information(self, "What If Studio", str(result))

    def _ai_failed(self, message):
        self.ai_status.setText("فشل: " + message)
        QMessageBox.critical(self, "AI workflow error", message)

    def ai_plan_story(self):
        story = self.story.toPlainText().strip()
        provider = self.selected_provider()
        if not story:
            QMessageBox.warning(self, "Missing story", "اكتب القصة أولاً."); return
        output, _ = QFileDialog.getSaveFileName(
            self, "Save story plan", "output/story-plan.json", "Story plan (*.json)")
        if not output:
            return
        def work():
            from rig2d.story_plan import plan_story_only
            plan = plan_story_only(story, output, provider=provider, resume=True)
            return json.dumps({
                "plan": str(Path(output).resolve()),
                "summary": plan["summary"],
                "resumed": plan["checkpoint"]["resumed"],
            }, ensure_ascii=False, indent=2)
        self.run_ai(work)

    def ai_export_rig_reference(self):
        folder = QFileDialog.getExistingDirectory(
            self, "Choose Rig2D reference output folder", "output")
        if not folder:
            return
        def work():
            from rig2d.character_generation import (build_rig_reference_prompt, rig_reference_schema, build_visual_style_reference)
            target = Path(folder)
            target.mkdir(parents=True, exist_ok=True)
            prompt_path = target / "rig_reference_prompt.txt"
            schema_path = target / "rig_schema.json"
            visual_path = target / "visual_style_reference.txt"
            prompt_path.write_text(build_rig_reference_prompt(), encoding="utf-8")
            schema_path.write_text(
                json.dumps(rig_reference_schema(), ensure_ascii=False, indent=2),
                encoding="utf-8")
            visual_path.write_text(build_visual_style_reference(), encoding="utf-8")
            return json.dumps({
                "prompt": str(prompt_path),
                "schema": str(schema_path),
                "visual_style": str(visual_path),
                "bones": 15,
                "layers": 14,
            }, ensure_ascii=False, indent=2)
        self.run_ai(work)

    def ai_import_rig_sheet(self):
        image_path, _ = QFileDialog.getOpenFileName(
            self, "Select character rig/model sheet", "output",
            "Character sheet images (*.png *.jpg *.jpeg *.webp)")
        if not image_path:
            return
        output = QFileDialog.getExistingDirectory(
            self, "Choose imported character package folder", "output")
        if not output:
            return
        provider = self.selected_provider()
        def work():
            from rig2d.rig_sheet_import import import_rig_sheet
            result = import_rig_sheet(image_path, output, provider=provider, resume=True)
            return json.dumps(result, ensure_ascii=False, indent=2)
        self.run_ai(work)

    def ai_generate_character_world(self):
        plan_path, _ = QFileDialog.getOpenFileName(
            self, "Select saved story plan", "output", "Story plan (*.json)")
        if not plan_path:
            return
        output = QFileDialog.getExistingDirectory(
            self, "Choose character and environment output folder", "output")
        if not output:
            return
        provider = self.selected_provider()
        def work():
            from rig2d.character_world import generate_character_world
            result = generate_character_world(plan_path, output, provider=provider, resume=True)
            return json.dumps(result, ensure_ascii=False, indent=2)
        self.run_ai(work)

    def ai_direct_world(self):
        world_path, _ = QFileDialog.getOpenFileName(
            self, "Select generated world manifest", "output",
            "World manifest (world_manifest.json)")
        if not world_path:
            return
        def work():
            from rig2d.world_director import direct_world_package
            result = direct_world_package(world_path)
            return json.dumps(result, ensure_ascii=False, indent=2)
        self.run_ai(work)

    def ai_image(self):
        prompt = self.image_prompt.text().strip()
        if not prompt:
            QMessageBox.warning(self, "Missing prompt", "اكتب وصف الصورة أولاً."); return
        path, _ = QFileDialog.getSaveFileName(self, "Save generated image", "output/ai_asset.png", "PNG image (*.png)")
        if not path: return
        provider = self.selected_provider()
        def work():
            from rig2d.ai_images import generate_image
            return generate_image(prompt, path, provider=provider)
        self.run_ai(work)

    def ai_render_episode(self):
        story = self.story.toPlainText().strip()
        env = Path(self.environment.text()).expanduser()
        character = self.character.text().strip()
        roster_path = self.character_roster.text().strip()
        provider = self.selected_provider()
        tts_provider = self.tts_provider.currentText()
        narration = self.narration.text().strip() or None
        try:
            target_duration = float(self.episode_minutes.text().strip()) * 60
            if target_duration <= 0: raise ValueError()
        except ValueError:
            QMessageBox.warning(self, "Invalid duration", "أدخل مدة صحيحة بالدقائق."); return
        if not story:
            QMessageBox.warning(self, "Missing story", "اكتب القصة أولاً."); return
        if not env.is_file():
            QMessageBox.warning(self, "Missing environment", "اختر ملف بيئة JSON صالحاً."); return
        if not character:
            QMessageBox.warning(self, "Missing character", "أدخل مسار ملف الشخصية."); return
        character_assets = None
        if roster_path:
            try:
                roster_file = Path(roster_path).expanduser()
                character_assets = json.loads(roster_file.read_text(encoding="utf-8"))
                if not isinstance(character_assets, dict) or not all(
                    isinstance(k, str) and (isinstance(v, str) or
                    (isinstance(v, dict) and isinstance(v.get("asset"), str)))
                    for k, v in character_assets.items()):
                    raise ValueError("roster must map character names to asset paths or identity records")
            except Exception as exc:
                QMessageBox.warning(self, "Invalid character roster", str(exc)); return
        if narration and not Path(narration).is_file():
            QMessageBox.warning(self, "Missing audio", "ملف التعليق الصوتي غير موجود."); return
        output, _ = QFileDialog.getSaveFileName(self, "Export episode", "output/episode.mp4", "MP4 video (*.mp4)")
        if not output: return
        def work():
            from produce_story import produce_story
            story_path = Path(output).with_suffix(".story.txt")
            story_path.parent.mkdir(parents=True, exist_ok=True)
            story_path.write_text(story, encoding="utf-8")
            result = produce_story(story_path, env, character, output, ai_provider=provider, narration=narration, target_duration_seconds=target_duration, character_assets=character_assets, tts_provider=tts_provider, render_engine=self.render_engine_manager)
            return json.dumps(result, ensure_ascii=False, indent=2)
        self.run_ai(work)

    def ai_voice(self):
        voice_text = self.voice_text.text().strip()
        if not voice_text:
            QMessageBox.warning(self, "Missing text", "أدخل نص الصوت أولاً."); return
        provider = self.selected_provider()
        extension = "mp3" if provider == "openai" else "wav"
        path, _ = QFileDialog.getSaveFileName(self, "Save generated audio",
            f"output/narration.{extension}", f"Audio (*.{extension})")
        if not path: return
        self.narration.setText(path)
        def work():
            from rig2d.ai_audio import generate_speech
            return generate_speech(voice_text, path, provider=provider)
        self.run_ai(work)

    def key(self):
        frame = self.slider.value()
        self.keys[frame] = {k: list(v) for k, v in self.stage.pose.items()}
        if self.stage.actor is not None:
            self.scene_actor_poses.setdefault(str(self.active_scene), {})[frame] = {k: list(v) for k, v in self.stage.actor_pose.items()}
        self.scene_keys[str(self.scene_select.currentIndex())] = self.keys
        self.status.setText(f"Frame {frame} / {self.frame_count}  ·  {len(self.keys)} keyframes")
        self.statusBar().showMessage(f"Keyframe added at frame {frame}", 2500)
        self._refresh_timeline_tracks()
        self._mark_dirty()
    def seek(self, f):
        frames = sorted(self.keys)
        if frames:
            a = max((k for k in frames if k <= f), default=frames[0])
            b = min((k for k in frames if k >= f), default=frames[-1])
            t = (f - a) / (b - a) if a != b else 0.0
            for joint in self.stage.pose:
                va, vb = self.keys[a][joint], self.keys[b][joint]
                values = []
                for axis in range(3):
                    delta = vb[axis] - va[axis]
                    if axis == 2:
                        delta = (delta + 180.0) % 360.0 - 180.0
                    values.append(va[axis] + delta * t)
                self.stage.pose[joint] = values
        actor_keys = self.scene_actor_poses.get(str(self.active_scene), {})
        if self.stage.actor is not None and actor_keys:
            actor_frames = sorted(actor_keys)
            aa = max((k for k in actor_frames if k <= f), default=actor_frames[0])
            bb = min((k for k in actor_frames if k >= f), default=actor_frames[-1])
            blend = (f - aa) / (bb - aa) if aa != bb else 0.0
            names = set(actor_keys[aa]) | set(actor_keys[bb])
            self.stage.actor_pose = {}
            for name in names:
                va, vb = actor_keys[aa].get(name, [0, 0, 0]), actor_keys[bb].get(name, [0, 0, 0])
                self.stage.actor_pose[name] = [va[i] + ((((vb[i] - va[i] + 180) % 360 - 180) if i == 2 else vb[i] - va[i]) * blend) for i in range(3)]
        self.stage.update()
        self.sync_rig_controls()
        self.status.setText(f"Frame {f} / {self.frame_count}  ·  {len(frames)} keyframes")
        self.frame_label.setText(f"{(f // self.fps) // 60:02d}:{(f // self.fps) % 60:02d}:{f % self.fps:02d}")
    def play(self):
        if self.timer.isActive():
            self.timer.stop()
        else:
            self.timer.start(max(1, round(1000 / self.fps)))
    def tick(self):
        self.slider.setValue((self.slider.value() + 1) % (self.frame_count + 1))
    def save(self, save_as=False):
        path = self.project_path if self.project_path and not save_as else ""
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, "Save project", self.project_path or "", "What If Project (*.whatif)")
        if not path:
            return False
        project_path = Path(path).expanduser().resolve()
        if project_path.suffix.lower() != ".whatif":
            project_path = project_path.with_suffix(".whatif")
        self._store_active_scene()
        asset_dir = project_path.parent / (project_path.stem + "_assets")

        def package_asset(source):
            if not source:
                return ""
            source_path = Path(source).expanduser().resolve()
            if not source_path.is_file():
                raise FileNotFoundError("Missing imported image: " + str(source_path))
            digest = hashlib.sha256(source_path.read_bytes()).hexdigest()[:16]
            suffix = source_path.suffix.lower() or ".png"
            asset_dir.mkdir(parents=True, exist_ok=True)
            filename = digest + suffix
            destination = asset_dir / filename
            if source_path != destination:
                shutil.copy2(source_path, destination)
            return (Path(asset_dir.name) / filename).as_posix()

        try:
            scene_ids = (set(self.scene_keys) | set(self.scene_poses) | set(self.scene_objects) |
                         set(self.scene_backgrounds) | set(self.scene_background_images) |
                         set(self.scene_actor_poses))
            packed_scenes = {}
            for scene_id in sorted(scene_ids, key=lambda value: int(value)):
                objects = [dict(obj) for obj in self.scene_objects.get(scene_id, [])]
                for obj in objects:
                    if obj.get("kind") == "image":
                        obj["path"] = package_asset(obj.get("path", ""))
                packed_scenes[scene_id] = {
                    "keys": self.scene_keys.get(scene_id, {}),
                    "pose": self.scene_poses.get(scene_id, DEFAULT),
                    "objects": objects,
                    "background": self.scene_backgrounds.get(scene_id, "#263448"),
                    "background_image": package_asset(self.scene_background_images.get(scene_id, "")),
                    "actor_keys": self.scene_actor_poses.get(scene_id, {}),
                }
            character_asset = ""
            if self.rigged_character_path:
                source_character = Path(self.rigged_character_path).resolve()
                if not source_character.is_file():
                    raise FileNotFoundError("Missing rigged character file: " + str(source_character))
                character_dir = asset_dir / "character"
                character_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source_character, character_dir / source_character.name)
                texture_source = source_character.parent / "textures"
                if texture_source.is_dir():
                    shutil.copytree(texture_source, character_dir / "textures", dirs_exist_ok=True)
                character_asset = (Path(asset_dir.name) / "character" / source_character.name).as_posix()
            data = {
                "format": "what-if-studio", "version": 4, "character_asset": character_asset,
                "scene_names": list(self.scene_catalog.names), "fps": self.fps,
                "frame_count": self.frame_count, "active_scene": self.active_scene,
                "pose": self.stage.pose, "scenes": packed_scenes,
            }
            temporary_project = project_path.with_name(project_path.name + ".tmp")
            try:
                temporary_project.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                temporary_project.replace(project_path)
            finally:
                temporary_project.unlink(missing_ok=True)
            self.project_path = str(project_path)
            self.is_dirty = False
            self._update_window_title()
            self.statusBar().showMessage("Project and imported images saved together", 4000)
            return True
        except (OSError, TypeError, ValueError) as exc:
            QMessageBox.critical(self, "Save failed", str(exc))
            return False

    def load(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open project", self.project_path or "", "What If Project (*.whatif)")
        if not path:
            return
        if not self._confirm_discard_changes():
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(data, dict): raise ValueError("Invalid project format")
            pose = data.get("pose", DEFAULT)
            if not isinstance(pose, dict) or set(pose) != set(DEFAULT): raise ValueError("Invalid character pose")
            for joint, values in pose.items():
                if not isinstance(values, list) or len(values) != 3 or not all(isinstance(v, (int, float)) for v in values): raise ValueError("Invalid pose values: " + joint)
            scenes = {}
            saved_fps = data.get("fps", self.fps)
            saved_frame_count = data.get("frame_count", self.frame_count)
            if type(saved_fps) is not int or not 1 <= saved_fps <= 120:
                raise ValueError("Invalid project frame rate")
            if type(saved_frame_count) is not int or not 1 <= saved_frame_count <= 10000:
                raise ValueError("Invalid project frame count")
            raw_scenes = data.get("scenes", {})
            if not isinstance(raw_scenes, dict): raise ValueError("Invalid scene data")
            # Validate all scene payloads before changing the live editor.
            project_root = Path(path).resolve().parent
            saved_names = data.get("scene_names")
            if saved_names is not None and (not isinstance(saved_names, list) or not saved_names or any(not isinstance(name, str) or not name.strip() for name in saved_names)):
                raise ValueError("Invalid scene names")
            allowed_props = {"sofa", "chair", "table", "bed", "lamp", "plant", "tree", "door", "window", "rectangle", "ellipse", "text", "image"}
            for scene_id, payload in raw_scenes.items():
                if not isinstance(scene_id, str) or not scene_id.isdigit() or not isinstance(payload, dict):
                    raise ValueError("Invalid scene entry")
                raw_keys = payload.get("keys", {})
                if not isinstance(raw_keys, dict): raise ValueError("Invalid keyframes")
                for frame, frame_pose in raw_keys.items():
                    try: number = int(frame)
                    except (TypeError, ValueError): raise ValueError("Invalid keyframe index: " + str(frame))
                    if number < 0 or number > 10000 or not isinstance(frame_pose, dict) or set(frame_pose) != set(DEFAULT):
                        raise ValueError("Invalid keyframe: " + str(frame))
                    for joint, values in frame_pose.items():
                        if not isinstance(values, list) or len(values) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
                            raise ValueError("Invalid keyframe pose: " + joint)
                scene_pose = payload.get("pose", DEFAULT)
                if not isinstance(scene_pose, dict) or set(scene_pose) != set(DEFAULT): raise ValueError("Invalid scene pose")
                for joint, values in scene_pose.items():
                    if not isinstance(values, list) or len(values) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
                        raise ValueError("Invalid scene pose: " + joint)
                actor_keys = payload.get("actor_keys", {})
                if not isinstance(actor_keys, dict): raise ValueError("Invalid actor keyframes")
                for frame, frame_pose in actor_keys.items():
                    try: number = int(frame)
                    except (TypeError, ValueError): raise ValueError("Invalid actor keyframe index: " + str(frame))
                    if number < 0 or number > 10000 or not isinstance(frame_pose, dict): raise ValueError("Invalid actor keyframe: " + str(frame))
                    for joint, values in frame_pose.items():
                        if not isinstance(joint, str) or not isinstance(values, list) or len(values) != 3 or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
                            raise ValueError("Invalid actor keyframe pose: " + str(joint))
                props = payload.get("objects", [])
                if not isinstance(props, list):
                    raise ValueError("Invalid scene furniture data")
                for obj in props:
                    if (not isinstance(obj, dict) or obj.get("kind") not in allowed_props
                            or not all(isinstance(obj.get(key), (int, float))
                                       and math.isfinite(obj[key]) for key in ("x", "y"))):
                        raise ValueError("Invalid scene furniture data")
                    scale = obj.get("scale", 1.0)
                    rotation = obj.get("rotation", 0.0)
                    if (not isinstance(scale, (int, float)) or not math.isfinite(scale)
                            or scale <= 0 or not isinstance(rotation, (int, float))
                            or not math.isfinite(rotation)):
                        raise ValueError("Invalid object transform")
                    if obj.get("kind") == "image" and not isinstance(obj.get("path"), str):
                        raise ValueError("Invalid scene image path")
                    if obj.get("kind") == "text" and not isinstance(obj.get("text", ""), str):
                        raise ValueError("Invalid text object")
                    if "color" in obj and (not isinstance(obj["color"], str) or not QColor(obj["color"]).isValid()):
                        raise ValueError("Invalid object color")
                background = payload.get("background", "#263448")
                if not isinstance(background, str) or not QColor(background).isValid():
                    raise ValueError("Invalid scene background color")
                image_paths = [obj.get("path", "") for obj in props if obj.get("kind") == "image"]
                image_paths.append(payload.get("background_image", ""))
                for image_path in image_paths:
                    if image_path:
                        if not isinstance(image_path, str): raise ValueError("Invalid scene image path")
                        candidate = Path(image_path)
                        resolved_image = candidate.resolve() if candidate.is_absolute() else (project_root / candidate).resolve()
                        if not candidate.is_absolute() and not resolved_image.is_relative_to(project_root):
                            raise ValueError("Scene image path escapes the project folder")
                        if not resolved_image.is_file():
                            raise FileNotFoundError("Missing scene image: " + str(resolved_image))
            character_asset = data.get("character_asset", "")
            if not isinstance(character_asset, str): raise ValueError("Invalid character asset path")
            candidate_actor = None
            if character_asset:
                character_path = Path(character_asset)
                if not character_path.is_absolute():
                    character_path = (project_root / character_path).resolve()
                    if not character_path.is_relative_to(project_root): raise ValueError("Character asset path escapes the project folder")
                if not character_path.is_file(): raise FileNotFoundError("Missing rigged character file: " + str(character_path))
                from rig2d.character import load_character
                candidate_actor = load_character(character_path)
                if not candidate_actor.parts: raise ValueError("Character has no drawable layers")
            for payload in raw_scenes.values():
                for frame_pose in payload.get("actor_keys", {}).values():
                    if candidate_actor is None and frame_pose: raise ValueError("Actor keyframes exist without a character asset")
                    if candidate_actor is not None and set(frame_pose) - set(candidate_actor.rig.bones):
                        raise ValueError("Actor keyframe references an unknown bone")
            named_count = len(saved_names) if isinstance(saved_names, list) else 3
            scene_count = max([int(key) + 1 for key in raw_scenes] + [named_count, 3])
            if not isinstance(saved_names, list) or len(saved_names) != scene_count:
                saved_names = [f"Scene {index + 1:02d}" for index in range(scene_count)]
            from rig2d.studio_workspace import SceneCatalog
            self.scene_catalog = SceneCatalog(saved_names)
            selected_scene = max(0, min(int(data.get("active_scene", 0)), scene_count - 1))
            self._rebuild_scene_selector(selected_scene)
            for scene, payload in raw_scenes.items():
                raw_keys = payload.get("keys", {}) if isinstance(payload, dict) else {}
                if not isinstance(raw_keys, dict): raise ValueError("Invalid keyframes")
                parsed = {}
                for frame, frame_pose in raw_keys.items():
                    number = int(frame)
                    if number < 0 or number > 10000 or not isinstance(frame_pose, dict) or set(frame_pose) != set(DEFAULT): raise ValueError("Invalid keyframe: " + str(frame))
                    for joint, values in frame_pose.items():
                        if not isinstance(values, list) or len(values) != 3 or not all(isinstance(v, (int, float)) for v in values): raise ValueError("Invalid keyframe pose: " + joint)
                    parsed[number] = frame_pose
                scenes[str(scene)] = parsed
                scene_pose = payload.get("pose", DEFAULT) if isinstance(payload, dict) else DEFAULT
                if not isinstance(scene_pose, dict) or set(scene_pose) != set(DEFAULT): raise ValueError("Invalid scene pose")
                for joint, values in scene_pose.items():
                    if not isinstance(values, list) or len(values) != 3 or not all(isinstance(v, (int, float)) for v in values): raise ValueError("Invalid scene pose: " + joint)
            if not scenes and isinstance(data.get("keys"), dict): scenes["0"] = {int(k): v for k, v in data["keys"].items()}
            active = max(0, min(int(data.get("active_scene", 0)), self.scene_select.count() - 1))
            self.scene_select.blockSignals(True)
            self.scene_select.setCurrentIndex(active)
            self.scene_select.blockSignals(False)
            self.scene_keys = scenes
            self.scene_actor_poses = {str(scene): {int(frame): values for frame, values in payload.get('actor_keys', {}).items()} for scene, payload in raw_scenes.items() if isinstance(payload, dict) and isinstance(payload.get('actor_keys', {}), dict)}
            self.rigged_character_path = data.get('character_asset', '')
            if self.rigged_character_path and not Path(self.rigged_character_path).is_absolute():
                self.rigged_character_path = str((Path(path).resolve().parent / self.rigged_character_path).resolve())
            self.stage.actor = candidate_actor
            self.stage.actor_path = self.rigged_character_path if candidate_actor is not None else ''
            if candidate_actor is not None:
                self.rig_joint.blockSignals(True)
                self.rig_joint.clear()
                self.rig_joint.addItems(list(self.stage.actor.rig.order))
                self.rig_joint.blockSignals(False)
                self.rig_note.setText('شخصية محمّلة: ' + str(len(self.stage.actor.parts)) + ' طبقة / ' + str(len(self.stage.actor.rig.bones)) + ' عظمة.')
                self._refresh_actor_timeline_tracks()
            else:
                self.rig_joint.blockSignals(True)
                self.rig_joint.clear()
                self.rig_joint.addItems(list(DEFAULT.keys()))
                self.rig_joint.blockSignals(False)
                self._refresh_actor_timeline_tracks()
            self.scene_poses = {str(scene): payload.get("pose", DEFAULT) for scene, payload in raw_scenes.items() if isinstance(payload, dict)}
            allowed_props = {"sofa", "chair", "table", "bed", "lamp", "plant", "tree", "door", "window", "rectangle", "ellipse", "text"}
            self.scene_objects = {}
            self.scene_backgrounds = {str(scene): payload.get('background', '#263448') for scene, payload in raw_scenes.items() if isinstance(payload, dict)}
            self.scene_background_images = {str(scene): payload.get('background_image', '') for scene, payload in raw_scenes.items() if isinstance(payload, dict)}
            for scene, payload in raw_scenes.items():
                props = payload.get("objects", []) if isinstance(payload, dict) else []
                if not isinstance(props, list) or any(not isinstance(obj, dict) or obj.get("kind") not in allowed_props | {"image"} or (obj.get("kind") == "image" and not isinstance(obj.get("path"), str)) or not all(isinstance(obj.get(k), (int, float)) for k in ("x", "y")) for obj in props):
                    raise ValueError("Invalid scene furniture data")
                restored = [dict(obj) for obj in props]
                for obj in restored:
                    if obj.get("kind") == "image" and isinstance(obj.get("path"), str) and obj["path"] and not Path(obj["path"]).is_absolute():
                        obj["path"] = str((Path(path).resolve().parent / obj["path"]).resolve())
                self.scene_objects[str(scene)] = restored
            for scene, image_path in list(self.scene_background_images.items()):
                if isinstance(image_path, str) and image_path and not Path(image_path).is_absolute():
                    self.scene_background_images[scene] = str((Path(path).resolve().parent / image_path).resolve())
            self.active_scene = active
            self.fps = saved_fps
            self.frame_count = saved_frame_count
            self.slider.setRange(0, self.frame_count)
            self.timer.setInterval(max(1, round(1000 / self.fps)))
            self.keys = scenes.get(str(active), {})
            self._refresh_timeline_tracks()
            self.stage.pose = {k: list(v) for k, v in self.scene_poses.get(str(active), pose).items()}
            self.stage.actor_pose = {}
            self.stage.objects = [dict(obj) for obj in self.scene_objects.get(str(active), data.get("objects", []))]
            self.stage.background = self.scene_backgrounds.get(str(active), '#263448')
            self.stage.background_image = self.scene_background_images.get(str(active), '')
            active_actor_keys = self.scene_actor_poses.get(str(active), {})
            self.stage.actor_pose = {k: list(v) for k, v in active_actor_keys.get(0, {}).items()} if active_actor_keys else {}
            if hasattr(self, 'background_choice'):
                bg_index = self.background_choice.findData(self.stage.background)
                self.background_choice.setCurrentIndex(max(0, bg_index))
            self.sync_prop_controls(-1) if hasattr(self, 'prop_list') else None
            self.stage.update()
            self.slider.setValue(0)
            self.seek(0)
            self.project_path = str(Path(path).resolve())
            self.is_dirty = False
            self._update_window_title()
            self.save_state.setText("●  PROJECT LOADED")
        except (OSError, json.JSONDecodeError, TypeError, ValueError, KeyError) as exc:
            QMessageBox.critical(self, "Open failed", str(exc))

if __name__=="__main__":
    app=QApplication(sys.argv); win=Editor(); win.show(); sys.exit(app.exec())
