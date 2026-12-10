import unittest
try:
    import cv2
    import numpy as np
except ImportError:
    cv2=None

@unittest.skipIf(cv2 is None,'OpenCV runtime required')
class SeamTests(unittest.TestCase):
    def test_known_seam_and_uniform_rejection(self):
        from pillar_seam import refine_seam
        image=np.full((300,200,3),190,dtype=np.uint8)
        for row in range(5):
            image[30+40*row:70+40*row,60:100]=20 if row%2 else 240
            image[30+40*row:70+40*row,100:140]=240 if row%2 else 20
        seam=refine_seam(image,[60,30,140,230])
        self.assertIsNotNone(seam)
        self.assertAlmostEqual(seam['x'],100,delta=2)
        self.assertIsNone(refine_seam(np.full_like(image,150),[60,30,140,230]))
    def test_clipped_rejection(self):
        from pillar_seam import refine_seam
        self.assertIsNone(refine_seam(np.zeros((300,200,3),dtype=np.uint8),[0,0,40,200]))

if __name__=='__main__':unittest.main()
