"""Painted signage. Runs in system Python because Blender's bundled Python has no font rendering."""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'


def text(draw, box, words, size, fill):
    font = ImageFont.truetype(FONT, size)
    x0, y0, x1, y1 = box
    l, t, r, b = draw.textbbox((0, 0), words, font=font)
    draw.text(((x0 + x1 - (r - l)) / 2 - l, (y0 + y1 - (b - t)) / 2 - t), words, font=font, fill=fill)


def weathered(image, seed):
    noise = Image.effect_noise(image.size, 70).filter(ImageFilter.GaussianBlur(1.5)).convert('L')
    dark = Image.new('RGB', image.size, (20, 17, 14))
    mask = noise.point(lambda v: max(0, min(190, (v - 150) * 2)))
    return Image.composite(dark, image, mask)


def board(words, sub, width, height, ground, ink, name):
    image = Image.new('RGB', (width, height), ground)
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, width - 9, height - 9), outline=ink, width=3)
    if sub:
        text(draw, (0, 18, width, height * .68), words, int(height * .46), ink)
        text(draw, (0, height * .66, width, height - 14), sub, int(height * .15), ink)
    else:
        text(draw, (0, 0, width, height), words, int(height * .58), ink)
    weathered(image, 1).save(os.path.join(HERE, 'textures', name))


os.makedirs(os.path.join(HERE, 'textures'), exist_ok=True)


def fascia(words, width, height, ground, ink, name):
    """Wide-set capitals that fill a shop's fascia, as a signwriter would space them."""
    image = Image.new('RGB', (width, height), ground)
    draw = ImageDraw.Draw(image)
    draw.rectangle((10, 8, width - 11, height - 9), outline=ink, width=3)
    font = ImageFont.truetype(FONT, int(height * .62))
    widths = [draw.textbbox((0, 0), letter, font=font)[2] for letter in words]
    gap = (width * .86 - sum(widths)) / (len(words) - 1)
    x = width * .07
    for letter, advance in zip(words, widths):
        draw.text((x, height * .14), letter, font=font, fill=ink)
        x += advance + gap
    weathered(image, 1).save(os.path.join(HERE, 'textures', name))


def two_lines(top, under, width, height, ground, ink, name):
    """A deep board with a big name over its trade, gilt on black, as the owner's exterior has it."""
    image = Image.new('RGB', (width, height), ground)
    draw = ImageDraw.Draw(image)
    draw.rectangle((10, 8, width - 11, height - 9), outline=ink, width=4)
    text(draw, (0, 10, width, height * .68), top, int(height * .52), ink)
    text(draw, (0, height * .64, width, height - 12), under, int(height * .2), ink)
    weathered(image, 1).save(os.path.join(HERE, 'textures', name))


def door_glass(name):
    """The lettered glass of the front doors: left and right halves of one sign."""
    width, height = 512, 256
    image = Image.new('RGB', (width, height), (16, 20, 24))
    draw = ImageDraw.Draw(image)
    gold = (188, 158, 92)
    for x0, x1, top, a, b in ((0, width // 2, 'KOVAR', 'FUNERAL', 'DIRECTORS'), (width // 2, width, '& SONS', 'EMBALMERS', 'NEW PROVIDENCE')):
        text(draw, (x0, 26, x1, 96), top, 46, gold)
        draw.line((x0 + 44, 104, x1 - 44, 104), fill=gold, width=2)
        text(draw, (x0, 118, x1, 158), a, 26, gold)
        text(draw, (x0, 162, x1, 202), b, 22, gold)
    weathered(image, 1).save(os.path.join(HERE, 'textures', name))


two_lines('KOVAR  &  SONS', 'FUNERAL DIRECTORS  &  EMBALMERS', 2048, 200, (26, 25, 22), (196, 170, 112), 'sign_kovar.png')
door_glass('sign_doors.png')
board('OLD QUARTER LINE', 'STREETCAR STOP', 768, 128, (44, 30, 22), (205, 180, 120), 'sign_stop.png')
fascia('NEW PROVIDENCE TRAMWAY', 1024, 64, (86, 60, 40), (214, 190, 130), 'sign_tram.png')


def chronicle(name):
    """The Chronicle's boards from chronicle_building_exterior.jpg, on one sheet so they cost one material:
    the main board over the stair in the top half, the two side boards below it."""
    W, H = 1024, 512
    ground, gilt, rim = (30, 34, 28), (214, 182, 104), (150, 120, 60)
    image = Image.new('RGB', (W, H), ground)
    draw = ImageDraw.Draw(image)
    serif = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
    plain = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'

    def centred(box, words, size, fill, face=serif):
        font = ImageFont.truetype(face, size)
        x0, y0, x1, y1 = box
        l, t, r, b = draw.textbbox((0, 0), words, font=font)
        draw.text(((x0 + x1 - (r - l)) / 2 - l, (y0 + y1 - (b - t)) / 2 - t), words, font=font, fill=fill)

    # Main board, 0..256: a gilt double frame, the name, the edition between rules, the trades.
    draw.rectangle((6, 6, W - 7, 249), outline=rim, width=4)
    draw.rectangle((16, 16, W - 17, 239), outline=gilt, width=2)
    centred((0, 26, W, 120), 'PROVIDENCE CHRONICLE', 70, gilt)
    centred((0, 124, W, 160), 'THE  EVENING  EDITION', 26, gilt, plain)
    for x0, x1 in ((150, 330), (W - 330, W - 150)):
        draw.line((x0, 142, x1, 142), fill=gilt, width=2)
    centred((0, 166, W, 232), 'DAILY NEWS, PRINTING & TELEGRAPH', 46, gilt)
    # The crest over the board's top edge: EST. 1898.
    draw.rectangle((W / 2 - 70, 0, W / 2 + 70, 22), fill=ground, outline=gilt, width=2)
    centred((W / 2 - 70, 0, W / 2 + 70, 22), 'EST. 1898', 16, gilt, plain)
    # Side boards, 256..384 left and right.
    for x0, top, under in ((0, 'PROVIDENCE', 'NEWS ROOMS'), (512, 'PRINTING PRESSES', 'BINDERY')):
        draw.rectangle((x0 + 6, 262, x0 + 505, 377), outline=rim, width=4)
        draw.rectangle((x0 + 14, 270, x0 + 497, 369), outline=gilt, width=2)
        centred((x0, 274, x0 + 512, 322), top, 40, gilt)
        centred((x0, 320, x0 + 512, 366), under, 40, gilt)
    # Neighbours' fascias, 384..512: J.H. Reed and the City Assessor, as on the sheet.
    for x0, words in ((0, 'J.H. REED  DRY GOODS'), (512, 'CITY ASSESSOR')):
        draw.rectangle((x0 + 6, 390, x0 + 505, 505), fill=(40, 34, 26), outline=rim, width=3)
        centred((x0, 396, x0 + 512, 500), words, 38, (200, 180, 130))
    weathered(image, 1).save(os.path.join(HERE, 'textures', name))


chronicle('sign_chronicle.png')
board("THE CAPTAIN'S REST", None, 1024, 128, (52, 30, 24), (190, 165, 110), 'sign_pub.png')


def hanging(words, name):
    """A small board on an iron bracket, lettered on two lines."""
    image = Image.new('RGB', (256, 224), (150, 140, 118))
    draw = ImageDraw.Draw(image)
    draw.rectangle((6, 6, 249, 217), outline=(50, 44, 36), width=5)
    for i, word in enumerate(words):
        text(draw, (0, 24 + i * 88, 256, 112 + i * 88), word, 50, (42, 36, 30))
    weathered(image, 2).save(os.path.join(HERE, 'textures', name))


def ghost(words, name):
    """An advertisement painted straight onto the brick, long ago. Same brick scale as the wall: 1.2 m a tile."""
    brick = Image.open(os.path.join(HERE, 'textures', 'env_brick.png')).convert('RGB')
    width, height = 1024, 182
    tile = round(1.2 / 6.7 * width)
    wall = Image.new('RGB', (width, height))
    small = brick.resize((tile, tile))
    for x in range(0, width, tile):
        for y in range(0, height, tile):
            wall.paste(small, (x, y))
    paint = Image.new('L', (width, height), 0)
    draw = ImageDraw.Draw(paint)
    text(draw, (0, 0, width, height), words, 118, 150)
    worn = Image.effect_noise((width, height), 90).filter(ImageFilter.GaussianBlur(.8)).point(lambda v: 255 if v > 118 else 90)
    paint = Image.composite(paint, Image.new('L', (width, height), 0), worn)
    Image.composite(Image.new('RGB', (width, height), (205, 200, 186)), wall, paint).save(os.path.join(HERE, 'textures', name))


hanging(('FUNERAL', 'BUSINESS'), 'sign_hanging.png')
ghost('KOVAR  &  SONS', 'sign_ghost.png')
board('A. MACINTYRE  PROVISIONS', None, 1024, 128, (34, 46, 40), (200, 192, 168), 'sign_macintyre.png')
board('E. VANCE  DRY GOODS & NOTIONS', None, 1024, 128, (72, 34, 30), (205, 185, 140), 'sign_vance.png')
board('HOBB & SON  GUNSMITHS', None, 1024, 128, (28, 28, 30), (190, 170, 120), 'sign_hobb.png')
board("PRUITT'S  SURGICAL SUPPLY", None, 1024, 128, (30, 42, 50), (198, 196, 180), 'sign_pruitt.png')
board("MARSH'S  AUCTION ROOMS", None, 1024, 128, (52, 40, 26), (205, 185, 140), 'sign_marsh.png')


def clock(name):
    """The Ashcombe tower clock: white dial, black numerals, stopped at nothing in particular."""
    import math
    size = 256
    image = Image.new('RGB', (size, size), (120, 120, 116))
    draw = ImageDraw.Draw(image)
    centre = size / 2
    draw.ellipse((6, 6, size - 7, size - 7), fill=(206, 204, 192), outline=(30, 28, 26), width=5)
    for hour in range(12):
        a = math.tau * hour / 12
        x, y = math.sin(a), -math.cos(a)
        draw.line((centre + x * 92, centre + y * 92, centre + x * 112, centre + y * 112), fill=(24, 22, 20), width=7)
    draw.line((centre, centre, centre + 58, centre - 26), fill=(20, 18, 16), width=7)
    draw.line((centre, centre, centre - 26, centre - 88), fill=(20, 18, 16), width=5)
    image.save(os.path.join(HERE, 'textures', name))


clock('sign_clock.png')
board('MARGARITA', None, 720, 96, (22, 22, 24), (188, 184, 168), 'sign_margarita.png')


def window_view(name):
    """What a window shows from inside: the street across the way, going into fog. The game tints it to the hour."""
    width, height = 512, 512
    image = Image.new('RGB', (width, height), (214, 220, 226))
    draw = ImageDraw.Draw(image)
    for y in range(height):
        t = y / height
        shade = int(226 - 26 * t)
        draw.line((0, y, width, y), fill=(shade - 8, shade - 3, shade + 2))
    far = [(0, 300), (70, 300), (70, 250), (120, 210), (170, 250), (170, 280), (250, 280), (250, 230), (300, 230), (300, 262), (370, 262), (370, 215), (420, 180), (470, 215), (470, 290), (512, 290), (512, 512), (0, 512)]
    draw.polygon(far, fill=(176, 183, 190))
    draw.polygon([(205, 262), (232, 90), (259, 262)], fill=(168, 176, 184))
    near = [(0, 372), (120, 372), (120, 322), (196, 276), (272, 322), (272, 358), (392, 358), (392, 316), (512, 316), (512, 512), (0, 512)]
    draw.polygon(near, fill=(120, 124, 128))
    for x, y in ((48, 400), (160, 400), (330, 396), (440, 372), (210, 340)):
        draw.rectangle((x, y, x + 34, y + 54), fill=(150, 142, 118))
    draw.rectangle((0, 462, width, height), fill=(96, 100, 104))
    image = image.filter(ImageFilter.GaussianBlur(5))
    glow = Image.new('RGB', image.size, (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((300, 330, 372, 402), fill=(120, 86, 40))
    glow = glow.filter(ImageFilter.GaussianBlur(26))
    from PIL import ImageChops
    ImageChops.add(image, glow).save(os.path.join(HERE, 'textures', name))


window_view('window_view.png')


def carved(words, width, height, name):
    """Letters cut into a sandstone band, shadowed in the cut, as over the college arch in the owner's art."""
    image = Image.new('RGB', (width, height), (176, 164, 140))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, int(height * .56))
    l, t, r, b = draw.textbbox((0, 0), words, font=font)
    x, y = (width - (r - l)) / 2 - l, (height - (b - t)) / 2 - t
    draw.text((x + 2, y + 2), words, font=font, fill=(214, 204, 182))
    draw.text((x, y), words, font=font, fill=(66, 56, 46))
    weathered(image, 3).save(os.path.join(HERE, 'textures', name))


carved('ASHCOMBE COLLEGE OF MEDICINE', 1024, 80, 'sign_college.png')
two_lines('CITY  MORGUE', 'OFFICE OF THE CORONER  ·  NO ADMITTANCE AFTER DARK', 1024, 160, (30, 30, 32), (186, 186, 176), 'sign_morgue.png')
