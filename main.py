"""What If Studio 2D desktop editor with integrated AI workflow tools."""
import sys, json, math, os
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QSlider, QLabel, QFileDialog, QComboBox,
    QTextEdit, QLineEdit, QMessageBox, QGroupBox, QFormLayout, QSplitter)

DEFAULT={"head":[0,-100,0],"torso":[0,-70,0],"left_arm":[-12,-65,-35],"right_arm":[12,-65,35],"left_leg":[-10,0,-15],"right_leg":[10,0,15]}
LENGTH={"torso":70,"left_arm":65,"right_arm":65,"left_leg":85,"right_leg":85}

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
        super().__init__(); self.setWindowTitle("What If Studio 2D"); self.resize(1180,820); self.keys={}
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick)
        root=QWidget(); self.setCentralWidget(root); layout=QVBoxLayout(root)
        splitter=QSplitter(Qt.Orientation.Vertical); layout.addWidget(splitter,1)
        self.stage=Stage(); splitter.addWidget(self.stage)
        panel=QWidget(); panel_layout=QVBoxLayout(panel); splitter.addWidget(panel)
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
        self.ai_status.setText(message); QMessageBox.information(self,"What If Studio",message)
    def run_ai(self, fn):
        try:
            result=fn(); self.report(str(result))
        except Exception as exc:
            self.ai_status.setText("AI error: "+str(exc)); QMessageBox.critical(self,"AI workflow error",str(exc))
    def ai_plan_story(self):
        def work():
            from rig2d.story_adapter import plan_story
            env=Path(self.environment.text()).expanduser()
            if not env.is_file(): raise ValueError("Select a valid environment manifest first")
            if not self.character.text().strip(): raise ValueError("Enter a character JSON path relative to the environment folder")
            outputs=plan_story(self.story.toPlainText(),{"default":str(env)},self.character.text().strip(),
                               ai_provider=self.selected_provider())
            return "Created scene manifests:\n"+"\n".join(map(str,outputs))
        self.run_ai(work)
    def ai_image(self):
        def work():
            from rig2d.ai_images import generate_image
            prompt=self.image_prompt.text().strip()
            if not prompt: raise ValueError("Enter an image prompt")
            path,_=QFileDialog.getSaveFileName(self,"Save generated image","output/ai_asset.png","PNG image (*.png)")
            if not path: return "Image generation cancelled"
            return generate_image(prompt,path,provider=self.selected_provider())
        self.run_ai(work)
    def ai_render_episode(self):
        def work():
            from produce_story import produce_story
            env=Path(self.environment.text()).expanduser()
            if not env.is_file(): raise ValueError("Select a valid environment manifest first")
            if not self.character.text().strip(): raise ValueError("Enter a character JSON path relative to the environment folder")
            if not self.story.toPlainText().strip(): raise ValueError("Enter a story first")
            output,_=QFileDialog.getSaveFileName(self,"Export episode","output/episode.mp4","MP4 video (*.mp4)")
            if not output: return "Episode export cancelled"
            story_path=Path(output).with_suffix(".story.txt")
            story_path.write_text(self.story.toPlainText(),encoding="utf-8")
            narration=self.narration.text().strip() or None
            result=produce_story(story_path,env,self.character.text().strip(),output,
                                 ai_provider=self.selected_provider(),narration=narration)
            return json.dumps(result,ensure_ascii=False,indent=2)
        self.run_ai(work)
    def ai_voice(self):
        def work():
            from rig2d.ai_audio import generate_speech
            text=self.voice_text.text().strip()
            if not text: raise ValueError("Enter narration text")
            extension="mp3" if self.selected_provider()=="openai" else "wav"
            path,_=QFileDialog.getSaveFileName(self,"Save generated audio",f"output/narration.{extension}",f"Audio (*.{extension})")
            if not path: return "Audio generation cancelled"
            result=generate_speech(text,path,provider=self.selected_provider())
            self.narration.setText(str(result))
            return result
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
