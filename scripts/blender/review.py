from pathlib import Path
import sys

import bpy
import numpy as np


folder = Path(__file__).resolve().parents[2] / 'assets/blender'
if '--study' in sys.argv:
    folder = folder / 'p1.6'


def read_render(view, width, height, source=folder):
    image = bpy.data.images.load(str(source / f'{view}.png'))
    image.scale(width, height)
    pixels = np.empty(width*height*4, dtype='f')
    image.pixels.foreach_get(pixels)
    return pixels.reshape(height,width,4)


def save_board(filename, board):
    height, width = board.shape[:2]
    image = bpy.data.images.new('Blender · C',width,height,alpha=False)
    image.pixels.foreach_set(board.ravel())
    image.filepath_raw = str(folder / filename)
    image.file_format = 'PNG'
    image.save()


views = [read_render(view,800,1200)[:,90:-90] for view in ('front','side','back')]
views.append(read_render('face',1200,1200))
save_board('review.png', np.concatenate(views, axis=1))

previous = folder.parent / 'p1.5'
if '--study' in sys.argv and previous.is_dir():
    rows = []
    for source in (folder,previous):
        views = [read_render(view,600,900,source)[420:,95:-95] for view in ('front','side','back')]
        views.append(read_render('rear-quarter',480,480,source))
        rows.append(np.concatenate(views,axis=1))
    save_board('hair-comparison.png',np.concatenate(rows,axis=0))
    rows = []
    for source in (folder,previous):
        views = [read_render(view,800,1200,source)[310:880,110:-110] for view in ('front','side','back')]
        rows.append(np.concatenate(views,axis=1))
    save_board('fabric-comparison.png',np.concatenate(rows,axis=0))
