from pathlib import Path

import bpy
import numpy as np


folder = Path(__file__).resolve().parents[2] / 'assets/blender'


def read_render(view, width, height):
    image = bpy.data.images.load(str(folder / f'{view}.png'))
    image.scale(width, height)
    pixels = np.empty(width*height*4, dtype='f')
    image.pixels.foreach_get(pixels)
    return pixels.reshape(height,width,4)


views = [read_render(view,800,1200)[:,90:-90] for view in ('front','side','back')]
views.append(read_render('face',1200,1200))
board = np.concatenate(views, axis=1)
height, width = board.shape[:2]
image = bpy.data.images.new('Blender · C',width,height,alpha=False)
image.pixels.foreach_set(board.ravel())
image.filepath_raw = str(folder / 'review.png')
image.file_format = 'PNG'
image.save()
