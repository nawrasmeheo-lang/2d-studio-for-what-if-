import unittest
from PIL import Image
from silhouette_rig import draw_silhouette
P={'head':(100,55),'neck':(100,72),'hip':(100,110),'elbow_l':(78,85),'hand_l':(70,105),'elbow_r':(122,85),'hand_r':(140,75),'knee_l':(85,140),'foot_l':(75,170),'knee_r':(115,140),'foot_r':(125,170)}
class SilhouetteTest(unittest.TestCase):
    def test_visible_and_alpha(self):
        im=Image.new('RGBA',(220,220)); draw_silhouette(im,P,{'expression':'angry','mouth':.5}); self.assertGreater(im.getbbox()[2]-im.getbbox()[0],30); self.assertEqual(im.getpixel((0,0)),(0,0,0,0))
    def test_mirror_and_warrior(self):
        a=Image.new('RGB',(220,220)); b=a.copy(); draw_silhouette(a,P,{'facing':1}); draw_silhouette(b,P,{'facing':-1},style='warrior'); self.assertNotEqual(a.tobytes(),b.tobytes())
    def test_blink_changes_eyes(self):
        a=Image.new('RGB',(220,220)); b=a.copy(); draw_silhouette(a,P,{'blink':0}); draw_silhouette(b,P,{'blink':1}); self.assertNotEqual(a.tobytes(),b.tobytes())
    def test_invalid_style(self):
        with self.assertRaises(ValueError): draw_silhouette(Image.new('RGB',(220,220)),P,{},style='bad')
if __name__=='__main__': unittest.main()
