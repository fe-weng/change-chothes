from pathlib import Path
import sys

import bpy
import numpy as np


root = Path(__file__).resolve().parents[2]
folder = root / 'assets/blender'
if '--study' in sys.argv:
    folder = folder / 'p1.13'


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

previous = folder.parent / 'p1.12'
if '--study' in sys.argv and previous.is_dir():
    # Match the crown-to-nape scale of C's rightmost view. Blender rows start at the bottom.
    reference = read_render('sakura-princess-c-turnaround-02',2304,1536,root)
    crops = [reference[-540:,1616:2192]]
    waists = [reference[-846:-580,1724:2084]]
    for source in (previous,folder):
        back = read_render('back',992,1488,source)
        crops.append(back[-561:-21,208:784])
        waists.append(back[-866:-600,316:676])
    save_board('back-comparison.png',np.concatenate(crops,axis=1))

    # Use the same three columns for the rear crown, hair bow and waist bow.
    details = []
    gap = np.ones((5,360,4),dtype='f')
    for crop, waist in zip(crops,waists):
        details.append(np.concatenate((waist,gap,crop[-540:-349,204:564],gap,crop[-158:,108:468])))
    save_board('accessories-comparison.png',np.concatenate(details,axis=1))

    # Align the tie heights, preserving the relative widths of the bows and curl openings.
    rows = []
    for view, ref_x, model_x in (('back',1895,476),('side',1056,377),('front',391,476)):
        crops = [reference[-810:-350,ref_x:ref_x+388]]
        for source in (previous,folder):
            crops.append(read_render(view,992,1488,source)[-838:-378,model_x:model_x+388])
        rows.append(np.concatenate(crops,axis=1))
    save_board('ponytail-comparison.png',np.concatenate(rows,axis=0))

    # Native resolution: keep fine streaks visible without thumbnail resampling.
    rows = []
    for view in ('rear-quarter','front-quarter'):
        crops = [read_render(view,1500,1500,source)[-1490:-760,945:1485]
                 for source in (previous,folder)]
        rows.append(np.concatenate(crops,axis=1))
    save_board('curl-lighting.png',np.concatenate(rows,axis=0))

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
