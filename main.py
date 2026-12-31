"""What If Studio 2D desktop editor with integrated AI workflow tools."""
import sys, json, math, os
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QPointF, QThread, Signal, QObject
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QSlider, QLabel, QFileDialog, QComboBox,
    QTextEdit, QLineEdit, QMessageBox, QGroupBox, QFormLayout, QSplitter, QScrollArea)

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
    def __init__(self):
        super().__init__(); self.pose={k:v[:] for k,v in DEFAULT.items()}; self.drag=None; self.setMinimumSize(480,300)
    def origin(self,k):
        x,y,_=self.pose[k]; return QPointF(self.width()/2+x,self.height()/2+y)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.fillRect(self.rect(),QColor("#161c27"))
        p.setPen(QPen(QColor("#e9ba78"),9))
        for k,v in self.pose.items():
            a=self.origin(k); r=math.radians(v[2]); b=a+QPointF(math.sin(r)*LENGTH.get(k,0),math.cos(r)*LENGTH.get(k,0))
            if k=="head":
                p.setBrush(QColor("#e9ba78")); p.drawEllipse(a,23,23)
            else: p.drawLine(a,b)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#55c8ff")); p.drawEllipse(a,5,5); p.setPen(QPen(QColor("#e9ba78"),9))
    def mousePressEvent(self,e):
        for k in self.pose:
            if (self.origin(k)-e.position()).manhattanLength()<24: self.drag=k; break
    def mouseMoveEvent(self,e):
        if self.drag:
            k=self.drag; d=e.position()-self.origin(k); self.pose[k][2]=math.degrees(math.atan2(d.x(),d.y())); self.update()
    def mouseReleaseEvent(self,e): self.drag=None

class Editor(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("What If Studio 2D"); self.resize(1280,860); self.keys={}
        self.setStyleSheet("QMainWindow, QWidget { background: #101722; color: #e8eef7; font-size: 13px; } QGroupBox { border: 1px solid #2b3a4d; border-radius: 10px; margin-top: 12px; padding: 12px; font-weight: 600; } QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: #73d5ff; } QPushButton { background: #24364b; color: #f3f7fb; border: 1px solid #3a526c; border-radius: 7px; padding: 8px 12px; } QPushButton:hover { background: #31516c; border-color: #73d5ff; } QLineEdit, QTextEdit, QComboBox { background: #182332; color: #f3f7fb; border: 1px solid #34465c; border-radius: 6px; padding: 7px; } QSlider::groove:horizontal { height: 6px; background: #34465c; border-radius: 3px; } QSlider::handle:horizontal { background: #73d5ff; width: 14px; margin: -5px 0; border-radius: 7px; } QScrollArea { border: none; }")
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick)
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root)
        splitter=QSplitter(Qt.Orientation.Vertical); layout.addWidget(splitter,1)
        self.stage=Stage(); splitter.addWidget(self.stage)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); panel=QWidget(); panel_layout=QVBoxLayout(panel); scroll.setWidget(panel); splitter.addWidget(scroll)
        toolbar=QHBoxLayout(); panel_layout.addLayout(toolbar)
        for title,action in [("Keyframe",self.key),("Play / Pause",self.play),("Save",self.save),("Open",self.load)]:
            b=QPushButton(title); b.clicked.connect(action); toolbar.addWidget(b)
        self.slider=QSlider(Qt.Orientation.Horizontal); self.slider.setRange(0,240); self.slider.valueChanged.connect(self.seek); panel_layout.addWidget(self.slider)
        self.status=QLabel("Frame 0 / 240"); panel_layout.addWidget(self.status)
        self.build_ai_panel(panel_layout)
    def build_ai_panel(self, parent):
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
        storybtn=QPushButton("AI: Plan story into scenes"); storybtn.clicked.connect(self.ai_plan_story); form.addRow(storybtn)
        self.image_prompt=QLineEdit(); self.image_prompt.setPlaceholderText("Describe an original 2D background or concept image")
        form.addRow("Image prompt",self.image_prompt)
        imagebtn=QPushButton("Generate image asset"); imagebtn.clicked.connect(self.ai_image); form.addRow(imagebtn)
        self.voice_text=QLineEdit(); self.voice_text.setPlaceholderText("Text for narration / dialogue")
        form.addRow("Voice text",self.voice_text)
        self.narration=QLineEdit(); narration_row=QHBoxLayout(); narration_row.addWidget(self.narration)
        narration_btn=QPushButton("Browse"); narration_btn.clicked.connect(lambda:self.pick_file(self.narration,"Audio (*.mp3 *.wav)")); narration_row.addWidget(narration_btn)
        form.addRow("Narration file for export (optional)",narration_row)
        voicebtn=QPushButton("Generate voice audio"); voicebtn.clicked.connect(self.ai_voice); form.addRow(voicebtn)
        renderbtn=QPushButton("AI: Render complete episode"); renderbtn.clicked.connect(self.ai_render_episode); form.addRow(renderbtn)
        self.ai_status=QLabel("Keys: OPENAI_API_KEY and GEMINI_API_KEY are read from environment variables.")
        form.addRow(self.ai_status); parent.addWidget(group)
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
        env = Path(self.environment.text()).expanduser()
        character = self.character.text().strip()
        provider = self.selected_provider()
        if not story:
            QMessageBox.warning(self, "Missing story", "اكتب القصة أولاً."); return
        if not env.is_file():
            QMessageBox.warning(self, "Missing environment", "اختر ملف بيئة JSON صالحاً أولاً."); return
        if not character:
            QMessageBox.warning(self, "Missing character", "أدخل مسار ملف الشخصية."); return
        def work():
            from rig2d.story_adapter import plan_story
            outputs = plan_story(story, {"default": str(env)}, character, ai_provider=provider)
            return "Created scene manifests:\\n" + "\\n".join(map(str, outputs))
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
        provider = self.selected_provider()
        narration = self.narration.text().strip() or None
        if not story:
            QMessageBox.warning(self, "Missing story", "اكتب القصة أولاً."); return
        if not env.is_file():
            QMessageBox.warning(self, "Missing environment", "اختر ملف بيئة JSON صالحاً."); return
        if not character:
            QMessageBox.warning(self, "Missing character", "أدخل مسار ملف الشخصية."); return
        if narration and not Path(narration).is_file():
            QMessageBox.warning(self, "Missing audio", "ملف التعليق الصوتي غير موجود."); return
        output, _ = QFileDialog.getSaveFileName(self, "Export episode", "output/episode.mp4", "MP4 video (*.mp4)")
        if not output: return
        def work():
            from produce_story import produce_story
            story_path = Path(output).with_suffix(".story.txt")
            story_path.parent.mkdir(parents=True, exist_ok=True)
            story_path.write_text(story, encoding="utf-8")
            result = produce_story(story_path, env, character, output, ai_provider=provider, narration=narration)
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
        self.keys[self.slider.value()]={k:v[:] for k,v in self.stage.pose.items()}; self.status.setText("Keyframe "+str(self.slider.value()))
    def seek(self,f):
        frames=sorted(self.keys)
        if frames:
            a=max((k for k in frames if k<=f),default=frames[0]); b=min((k for k in frames if k>=f),default=frames[-1]); t=(f-a)/(b-a) if a!=b else 0
            for k in self.stage.pose:
                va,vb=self.keys[a][k],self.keys[b][k]; self.stage.pose[k]=[va[i]+(vb[i]-va[i])*t for i in range(3)]
        self.stage.update(); self.status.setText(f"Frame {f} / 240 | Keys {len(frames)}")
    def play(self):
        if self.timer.isActive(): self.timer.stop()
        else: self.timer.start(42)
    def tick(self): self.slider.setValue((self.slider.value()+1)%241)
    def save(self):
        f,_=QFileDialog.getSaveFileName(self,"Save","","What If (*.whatif)")
        if f:
            with open(f,"w",encoding="utf-8") as out: json.dump({"pose":self.stage.pose,"keys":self.keys},out)
    def load(self):
        f,_=QFileDialog.getOpenFileName(self,"Open","","What If (*.whatif)")
        if f:
            with open(f,encoding="utf-8") as src: d=json.load(src)
            self.stage.pose=d["pose"]; self.keys={int(k):v for k,v in d["keys"].items()}; self.stage.update()

if __name__=="__main__":
    app=QApplication(sys.argv); win=Editor(); win.show(); sys.exit(app.exec())
