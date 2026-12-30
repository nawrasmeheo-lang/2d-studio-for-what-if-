import sys, json, math
from PySide6.QtCore import Qt, QTimer, QPointF
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QPushButton,QSlider,QLabel,QFileDialog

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
  super().__init__(); self.setWindowTitle("What If Studio 2D"); self.resize(950,650); self.keys={}; self.timer=QTimer(self); self.timer.timeout.connect(self.tick)
  w=QWidget(); self.setCentralWidget(w); l=QVBoxLayout(w); self.stage=Stage(); l.addWidget(self.stage,1)
  bar=QHBoxLayout(); l.addLayout(bar)
  for title,action in [("Keyframe",self.key),("Play / Pause",self.play),("Save",self.save),("Open",self.load)]:
   b=QPushButton(title); b.clicked.connect(action); bar.addWidget(b)
  self.slider=QSlider(Qt.Orientation.Horizontal); self.slider.setRange(0,240); self.slider.valueChanged.connect(self.seek); l.addWidget(self.slider); self.status=QLabel("Frame 0 / 240"); l.addWidget(self.status)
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
   with open(f,"w") as out: json.dump({"pose":self.stage.pose,"keys":self.keys},out)
 def load(self):
  f,_=QFileDialog.getOpenFileName(self,"Open","","What If (*.whatif)")
  if f:
   with open(f) as src: d=json.load(src)
   self.stage.pose=d["pose"]; self.keys={int(k):v for k,v in d["keys"].items()}; self.stage.update()
if __name__=="__main__":
 app=QApplication(sys.argv); win=Editor(); win.show(); sys.exit(app.exec())
