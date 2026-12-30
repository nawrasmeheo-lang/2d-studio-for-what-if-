import argparse
from pathlib import Path
from director import direct_story
from montage_engine import encode_scenes

def generate(story,output="output/episode.mp4",fps=24):
    scenes=direct_story(story)
    return encode_scenes(scenes,output,fps=fps)

def gui():
    from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QTextEdit,QPushButton,QLabel
    from PySide6.QtCore import QThread,Signal
    class Worker(QThread):
        done=Signal(str)
        def __init__(self,story): super().__init__(); self.story=story
        def run(self):
            try: self.done.emit(str(generate(self.story)))
            except Exception as e: self.done.emit("Error: "+str(e))
    app=QApplication.instance() or QApplication([])
    w=QWidget(); w.setWindowTitle("WHAT IF — Automatic Animation")
    layout=QVBoxLayout(w); editor=QTextEdit(); editor.setPlaceholderText("اكتب القصة هنا")
    status=QLabel("اكتب القصة ثم اضغط إنتاج"); button=QPushButton("إنتاج الفيديو")
    layout.addWidget(editor); layout.addWidget(button); layout.addWidget(status)
    def start():
        if not editor.toPlainText().strip(): return
        button.setEnabled(False); status.setText("جارٍ الإنتاج...")
        w.worker=Worker(editor.toPlainText())
        def finish(msg):
            status.setText(msg); button.setEnabled(True)
        w.worker.done.connect(finish); w.worker.start()
    button.clicked.connect(start); w.resize(600,450); w.show(); app.exec()

def main():
    p=argparse.ArgumentParser(); p.add_argument("--story"); p.add_argument("--output",default="output/episode.mp4"); p.add_argument("--gui",action="store_true")
    a=p.parse_args()
    if a.gui: gui()
    elif a.story: print(generate(Path(a.story).read_text(encoding="utf-8"),a.output))
    else: p.error("Use --story or --gui")
if __name__=="__main__": main()
