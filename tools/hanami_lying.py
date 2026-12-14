"""The cherry petals lying on the street on the hanami days (street.js HANL, 1 to 12 April): their shapes from generated
drafts, brought down to the painting, on the model of the snow lying (tools/snow_lying.py, whose functions it uses).

    python3 tools/hanami_lying.py --prepare [--keep-input]   no call: renders the street at 14 h (Playwright, as tools/poster.py)
                                                         into tools/src/edits/hanami_lying_in14.webp, then writes each crop's
                                                         input and the exact text it will be sent (hanami_lying_<crop>_in.webp,
                                                         _prompt.txt); --keep-input reuses the render there. Prints the estimate
    python3 tools/hanami_lying.py --ask [CROP ...]       asks the image service for the drafts (no crop named: every crop that has
                                                         none yet; named: those, again), from the files --prepare wrote: the
                                                         whole batch's cost checked against the balance first, then the balance
                                                         before each call against the floor (HANAMI_FLOOR, default 2.00 $), as
                                                         tools/snow_lying.py; the key from the environment, never written. Then
                                                         the rebuild below (no call) and the preview
    python3 tools/hanami_lying.py                        rebuilds assets/hanami_lying.webp and street.js's HANL_D line from the
                                                         saved drafts (hanami_lying_<crop>_draft.webp), no call
    python3 tools/hanami_lying.py --preview DIR          the petals as kept, pasted on the 14 h input (DIR/hanami_pasted.png)
    python3 tools/hanami_lying.py --masks DIR            the crops and where petals may lie, over the 14 h input, x2 (DIR/crops.png)
    python3 tools/hanami_lying.py --estimate             the calls and their cost

When the credit allows (all or nothing: the date rule, the falling petals and the posters wait for this layer):
  1. python3 tools/hanami_lying.py --prepare             (the street as it is that day)
  2. python3 tools/hanami_lying.py --ask                 (5 calls, about 1.00 $; the rebuild follows)
  3. look at the preview and at the street with ?hanami, object by object (R17); a crop that fails: --ask CROP (a new draft,
     never a patch: R27)
  4. python3 tools/build_street.py; the ?v= of street.min.js in index.html
  5. python3 tools/poster.py                             (renders the hanami posters, now that the layer exists, and turns on
                                                         index.html's switch for them)

Where petals settle (agents' day17d check.md, the sources there; the brief of 14/12: a windless April day): a Somei-Yoshino
sheds every petal within a week of full bloom, with or without wind (Weathernews, 10/4/2024), so in the window the ground
under and near the trees takes a fresh fall every day. On a wet street a petal sticks flat where it lands (the street is
always wet: its rain); what moves them afterwards is the traffic's and the sweepers' push and the running water: two-thirds
of a road's loose material lies within 0.5 m of the kerb (Deletic and Orr 2005, J. Environ. Eng. 131(1)), where the gutter
carries it to the grates; on still water a floating petal drifts to the water's edge and stays there (the meniscus pulls a
floating body to the rim: the « Cheerios effect », Vella and Mahadevan 2005, Am. J. Phys. 73(9):817): the rafts at the
puddles' rims, 花筏. So, by zone (ZONES, in scene px): the open road and walks a thin even scatter of single petals (sparser
in the cars' path), the kerb band (0.5 m of road against each kerb, the gutters) the densest, the low faces painted from
above (steps, sills, the bench's seat, the machines' plinths, under 1.41 m: the eye) a few each, the puddles' rims their
rafts, the far street under the cherry (20-30 m, a petal there under a pixel) only as a faint film where they pile, and the
lean-to's tiles (a low pent roof the painting shows from above: wet petals stick on a 25-degree slope) a scatter. Never on a
wall, glass, a sign, a lamp, a steep or unseen roof, the eaves and awnings seen from below, the sky, Fuji, the cherry's crown,
his study, Naruto's windows, balcony and roof, the giant screen (NEVER, the snow's), the right gutter's water line (HANA's own
floating petals, 花筏, run there) or anything a comp paints over the ground (the machines' fronts).

Bringing a draft down (no petal drawn by code: their shapes are the drafts'): registered on its input (tools/snow_lying.py's
register, on these files), averaged to the scene's pixels; a pixel is a petal where the draft made it pinker and lighter
than the painting, inside its zone; in the open zones a piece no larger than a petal at its depth (twice true, as the falling
ones), past 15 m only the pieces of 3 px and more (a lone pixel there is a speck), past 20 m only a film (pieces of 4 px and
more, each in its mean colour); a few tone families per group (the ground's crops pooled; one tone a petal family, R29); the
lights' lift taken off the ground's petals (the street adds it by the hour, as for the snow); written in SNOWL's format so
the street lights them as it lights the snow (assets/hanami_lying.webp: its top half the petals, alpha 254 on the ground,
255 above it, 253 over a comp's sill; its bottom half their light codes, tools/snow_lying.py light()).
"""
import base64, hashlib, io, json, os, subprocess, sys, tempfile, urllib.request
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snow_lying as SL                                       # (its registration, masks, light codes and API calls)

ROOT, EDITS, IW, IH = SL.ROOT, SL.EDITS, SL.IW, SL.IH
PFX = 'hanami_lying_'
INPUT = PFX + 'in14.webp'
ASSET = os.path.join('assets', 'hanami_lying.webp')
HOUR = 14

# crop: scene box (x0, y0, x1, y1), the answer's size (w, h) (the snow's boxes for the same surfaces: their registration known)
CROPS = {
    'groundL': ((0, 470, 520, 817), (1536, 1024)),
    'groundM': ((468, 470, 988, 817), (1536, 1024)),
    'groundR': ((936, 470, 1456, 817), (1536, 1024)),
    'centre': ((736, 420, 1016, 700), (1024, 1024)),
    'lean': ((1176, 210, 1456, 490), (1024, 1024)),
}
COST = {(1536, 1024): 0.183, (1024, 1024): 0.225}            # $ a call (the snow's thirteen, 13/12: 0.182-0.184 and 0.225)
RETRY = (1, 2)                                                # crops redone after the object-by-object check, as the snow's
FLOOR = float(os.environ.get('HANAMI_FLOOR', '2.0'))         # never a call under it

# ---- the 14 h input: the street as the drafts must keep it ----
# 14 h (the painted evening, no grade), reduced motion (no rain, no petal in the air, nothing moving), Math.random seeded 1212
# (the snow's input's seed), every home's window lit as under a poster (the draft lights its petals by every source; the
# street scales each by its level), no snow, no hanami; the renderer's own picture (no title, no page over it)
CAPTURE = r"""
// (written by tools/hanami_lying.py) node capture.js <url> <out.png>: the street at rest, its renderer's picture
const pw = require('playwright'), fs = require('fs');
const [url, out] = process.argv.slice(2);
(async () => {
  const b = await pw.chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1456, height: 816 }, deviceScaleFactor: 1, reducedMotion: 'reduce', serviceWorkers: 'block' });
  await ctx.addInitScript(() => {
    let a = 1212; Math.random = function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    Object.defineProperty(window, '__poster', { value: { on: true }, writable: false });   // (the homes' windows lit, as under a poster)
  });
  await ctx.route(/\/assets\/street(\.min)?\.js(\?.*)?$/, async (route) => {
    const r = await route.fetch(); let s = fs.readFileSync(process.env.STREET_SRC, 'utf8');
    const rep = (a, c) => { if (s.indexOf(a) < 0) throw new Error('street.js changed: ' + a.slice(0, 50)); s = s.replace(a, c); };
    rep('THREE.DefaultLoadingManager.onLoad = () => {', 'THREE.DefaultLoadingManager.onLoad = () => { window.__loaded = true;');
    rep('\n  frame();\n  if (reduced) setTimeout(frame, 800);', '\n  window.__S = { frame, renderer, FADE, LATE };\n  frame();\n  if (reduced) setTimeout(frame, 800);');
    await route.fulfill({ response: r, body: s, headers: { ...r.headers(), 'content-length': undefined } });
  });
  const p = await ctx.newPage(); const errs = [];
  p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await p.goto(url, { waitUntil: 'load', timeout: 120000 });
  await p.waitForFunction(() => window.__S && window.__loaded && window.__S.FADE.done && window.__S.LATE.pending === 0, null, { timeout: 180000, polling: 250 });
  await p.waitForTimeout(2500);
  const png = await p.evaluate(() => { const S = window.__S; S.frame(); return S.renderer.domElement.toDataURL('image/png'); });
  fs.writeFileSync(out, Buffer.from(png.split(',')[1], 'base64'));
  if (errs.length) { console.error(errs.join('\n')); process.exit(2); }
  await b.close();
})();
"""


def render_input(out=None):
    """The 14 h street rendered now (CAPTURE), saved as the drafts' input (lossless WebP)."""
    from poster import serve                                     # (the repository served on a free port)
    srv, port = serve()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            js = os.path.join(tmp, 'capture.js'); open(js, 'w').write(CAPTURE); png = os.path.join(tmp, 'in14.png')
            env = dict(os.environ, STREET_SRC=os.path.join(ROOT, 'assets', 'street.js'))
            if 'NODE_PATH' not in env:
                g = subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip()
                if g: env['NODE_PATH'] = g
            subprocess.run(['node', js, f'http://127.0.0.1:{port}/index.html?hour={HOUR}&nosnow&nohanami', png], check=True, env=env)
            im = Image.open(png).convert('RGB')
    finally:
        srv.shutdown()
    assert im.size == (IW, IH), im.size
    out = out or os.path.join(EDITS, INPUT)
    im.save(out, 'WEBP', lossless=True, quality=100, method=6, exact=True)
    print('input:', os.path.relpath(out, ROOT), im.size)
    return out


# ---- what each draft is asked: one style text, then the crop's own list ----
STYLE = """Edit this image. It is a crop of a pixel-art painting of a quiet Japanese side street at dusk after rain (a pink-gold sunset sky, wet asphalt and paving with puddles that mirror the lights, lit shop fronts and neon signs). Return the SAME picture: the same framing, every building, object, edge, window, sign, letter, character, reflection and colour exactly where and as it is, the same painter's style and palette. Change only one thing: it is the first week of April, the cherry trees of the neighbourhood are shedding their petals (Somei-Yoshino: single petals, pale pink almost white, the base of each a little deeper pink), and on this windless day fallen petals now lie on the ground.

How the petals must look:
- Single petals lying flat, each one a tiny separate oval: no flowers, no blossom clusters, no leaves, no twigs. On the wet dark asphalt and paving they are stuck flat, a little darker and more translucent (wet); on a dry step a little paler.
- Where they lie (no wind: they fell straight down, then the cars, the feet and the running water moved them): a light, even, sparse scatter over the open road and pavement, sparser in the middle of the road where the cars drive; a denser band right along the foot of each kerb in the wet gutter, densest near the drain grates; floating petals in a narrow band along the edges of each puddle, touching its rim (hanaikada), the middle of the puddle clear and still mirroring the lights; a few on the steps and on the low ledges and seats that face the sky.
- Lit by the dusk and by each light near them, as the ground under them is: warm under the shop lights and the street lamp, cold white before the vending machines, red-orange by the red lanterns and neon, cyan or magenta by those neons; in the shade a muted pink-violet.
- Painted in the same crisp pixel-art manner as the rest: flat tones, one to three tones per petal, crisp edges, no outline, no glow, no blur, no gradient.
- Do NOT draw falling petals or anything in the air. Do NOT put petals on walls, doors, windows, glass, signs, lamps, machines, poles, people or characters, above a person's eye height, on the sky, the mountain or the trees. Do NOT add, remove or move anything else. No text, no people, no new objects."""

PROMPTS = {
    'groundL': """This crop is the left of the street at ground level: a karate dojo's lit paper doors and its stone step, a sweets shop (だがし) with its open door and an old lady inside, a retro drinks machine and three lit vending machines under a small tiled canopy, a wooden bench with a flower pot, an oden shop with its lanterns; the wide paved sidewalk in front, its kerb, and the edge of the wet road with a white line.
Petals here (the image is about 3 times the painting's pixels): each petal 3 to 9 px long, smaller further back.
- The sidewalk: a sparse even scatter of single petals over the paving, a few more against the foot of the walls and in the corners of the doorsteps, some on the dojo's stone step, two or three on the bench's seat, a few round the feet of the machines.
- The puddles on the sidewalk: petals floating in a thin band along their edges, their middles clear.
- The kerb and the road: along the foot of the kerb in the road a narrow band of many petals stuck in the wet gutter; on the road a few scattered single petals.
- Keep exactly as they are: everything above the ground (the doors, windows, signs, machines, the bench's back, the lanterns, the old lady), the white line, the reflections in the water.""",
    'groundM': """This crop is the middle of the street at ground level, seen from a pedestrian's eye: the wet road going away to a far zebra crossing and a cross street, with the white painted 止まれ letters and the lane lines on the asphalt; the left sidewalk and its kerb before an oden shop and a grey building with a lit study window and a shutter; far away a railing and a town in the valley; on the right a wooden house with lit windows, a Pokémon Center corner with a red awning and lit glass doors, and a dark building with a bicycle against it.
Petals here (the image is about 3 times the painting's pixels): each petal 3 to 7 px long at the bottom, 1 to 2 px far up the street.
- The road: a light even scatter of single petals stuck flat on the wet asphalt, fewer in the two wheel paths down its middle, a few on the white paint of the letters and the lines; along both kerbs a narrow band of many petals in the gutters, densest by the drain grates; the puddles on the road: petals floating along their rims, their middles clear and still mirroring the lights.
- The far end: more petals on the far sidewalk and the crossing on the right, under the cherry tree that stands behind the houses there (out of this picture), a faint pink drift along the far kerb; they are far away: tiny, a pixel or two, never big dots.
- The sidewalks: a sparse scatter, a few more at the foot of the walls.
- Keep exactly as they are: every wall, door, window (the lit study window above all), sign, lantern, the awning, the bicycle, the railing, the far town, the sky: petals only on the ground.""",
    'groundR': """This crop is the right of the street at ground level: a utility pole; a dark building with a lit glazed entrance and a doormat before it; a ramen shop with its lit glass front, the customers inside, its red noren and its stone step; the dark corner of the arcade and its pink-lit doorway; the sidewalk in front, its kerb, and the edge of the wet road with a white line.
Petals here (the image is about 3 times the painting's pixels): each petal 3 to 9 px long, smaller further back.
- The sidewalk: a sparse even scatter of single petals, a few more against the foot of the walls and round the pole's foot, a few on the doormat and on the ramen shop's stone step.
- The puddles: petals floating in a thin band along their rims, their middles clear.
- The kerb: along its foot in the road a narrow band of many petals stuck in the wet gutter; the road at the left: a few single petals.
- Keep exactly as they are: the pole, every wall, door, window, the shop and its people, the noren, the arcade's room and its floor (no petals inside), the reflections.""",
    'centre': """This crop is the far end of the street on the right, far away: a two-storey wooden house with lit windows and a paper lantern by its door; a small shop with a round red-and-white ball sign and a red curved awning over its lit glass door, a boy in red with a small yellow creature sitting on its roof edge; a big cherry tree in full bloom above and behind them; on the right a dark building with a lit shop window and a bicycle; the far sidewalk, the far zebra crossing and the road's far end at the bottom.
Petals here (the image is about 3.7 times the painting's pixels; all of this is 20 to 30 metres away): a fallen petal is smaller than a pixel here, so they show only where many lie together: a faint pale pink drift on the far sidewalk under the cherry tree and along the far kerb, thinning toward the left, a light pink speckle on the far crossing and the road; never single big dots, never a carpet.
- Keep exactly as they are: the cherry tree and its blossoms, the house, the shop, the ball sign, the awning, the windows, the lantern, the bicycle, the boy and the yellow creature, the walls, the sky: petals only on the ground.""",
    'lean': """This crop is the right side of the street above the shops: at the top left a lit window behind a balcony railing; a dark wall with a small lamp; a red neon sign in Japanese letters on the left; on the right an air-conditioner outdoor unit on brackets, standing on a long tiled lean-to roof that slopes gently down toward the street, its round tile ends along its gutter; under it a neon GAME sign (a cyan pixel invader, pink letters) and the pink-lit arcade room.
Petals here (the image is about 3.7 times the painting's pixels): each petal 3 to 6 px long.
- The tiled lean-to roof: a sparse scatter of single petals stuck flat on the wet tiles, a few more caught in the grooves between the tile courses and along the top of the gutter; none hanging over its edge.
- Keep exactly as they are: the balcony, its railing and the lit window, the red neon sign and its letters, the wall lamp, the GAME sign, the arcade's room, the walls, the air-conditioner and its brackets: petals only on the roof's tiles.""",
}


def crop_input(name):
    """The crop of the 14 h input, scaled by nearest neighbour to the answer's size (the ground crops run one row past the
    frame: its last row again, as the snow's)."""
    (x0, y0, x1, y1), size = CROPS[name]
    im = Image.open(os.path.join(EDITS, INPUT)).convert('RGB')
    pad = Image.new('RGB', (IW, IH + 8)); pad.paste(im, (0, 0))
    pad.paste(im.crop((0, IH - 1, IW, IH)).resize((IW, 8)), (0, IH))
    return pad.crop((x0, y0, x1, y1)).resize(size, Image.NEAREST)


def files(name):
    return {k: os.path.join(EDITS, f'{PFX}{name}_{k}.{e}') for k, e in (('in', 'webp'), ('prompt', 'txt'), ('draft', 'webp'))}


def prepare(keep=False):
    """No call: the input rendered (or kept), each crop's input and the exact text it will be sent written."""
    if not keep or not os.path.exists(os.path.join(EDITS, INPUT)):
        render_input()
    for n in CROPS:
        f = files(n)
        crop_input(n).save(f['in'], 'WEBP', lossless=True, quality=100, method=6, exact=True)
        open(f['prompt'], 'w', encoding='utf-8').write(STYLE + '\n\n' + PROMPTS[n] + '\n')
        print(n, CROPS[n][0], '->', CROPS[n][1], os.path.relpath(f['in'], ROOT), os.path.relpath(f['prompt'], ROOT))
    estimate()


def estimate(names=None):
    """The calls and their cost: the crops, then the retries the snow needed (one or two redone after the check)."""
    names = names or list(CROPS)
    base = sum(COST[CROPS[n][1]] for n in names)
    lo, hi = base + RETRY[0] * COST[(1536, 1024)], base + RETRY[1] * COST[(1024, 1024)]
    print(f'{len(names)} calls, {base:.2f} $; with {RETRY[0]}-{RETRY[1]} redone, {len(names) + RETRY[0]}-{len(names) + RETRY[1]} calls, '
          f'{lo:.2f}-{hi:.2f} $; never under the floor {FLOOR:.2f} $ (so a balance of {FLOOR + base:.2f} $ asks them all, {FLOOR + hi:.2f} $ with the retries)')
    return base, lo, hi


def ask(names, floor=FLOOR):
    """The drafts: the batch's cost against the balance first (all or none), then each call as tools/snow_lying.py's (the
    balance before it against the floor; the answer saved; its cost printed)."""
    for n in names:
        if not os.path.exists(files(n)['in']) or not os.path.exists(files(n)['prompt']):
            sys.exit(f'{n}: no input or prompt: run --prepare first')
    need = sum(COST[CROPS[n][1]] for n in names)
    bal = SL.credits()
    if bal - need < floor:
        sys.exit(f'balance {bal:.3f} $: the {len(names)} drafts ({need:.2f} $) would end under the floor {floor:.2f} $: no call')
    for n in names:
        f = files(n); (_, size) = CROPS[n]
        inp = Image.open(f['in']).convert('RGB'); text = open(f['prompt'], encoding='utf-8').read().strip()
        bal = SL.credits()
        if bal < floor:
            sys.exit(f'balance {bal:.3f} $ under the floor {floor} $: no call')
        buf = io.BytesIO(); inp.save(buf, 'PNG')
        ar = '1:1' if size[0] == size[1] else ('3:2' if size[0] > size[1] else '2:3')
        body = {'model': SL.MODEL, 'prompt': text, 'aspect_ratio': ar, 'quality': 'high', 'n': 1, 'output_format': 'png',
                'input_references': [{'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode()}}]}
        req = urllib.request.Request('https://openrouter.ai/api/v1/images', data=json.dumps(body).encode(),
                                     headers={'Authorization': 'Bearer ' + SL.api_key(), 'Content-Type': 'application/json'})
        try:
            d = json.loads(urllib.request.urlopen(req, timeout=900).read())
        except urllib.error.HTTPError as e:
            sys.exit(f'{n}: refused, {e.code}: {e.read()[:400]!r}; balance after {SL.credits():.3f} $')
        im = Image.open(io.BytesIO(base64.b64decode(d['data'][0]['b64_json']))).convert('RGB')
        im.save(f['draft'], 'WEBP', lossless=True, quality=100, method=6)
        print(f'{n}: answer {im.size}, cost {d.get("usage", {}).get("cost")} $, balance {bal:.3f} -> {SL.credits():.3f} $')


# ---- where a petal may lie (scene px): the zones, each with its own rule ----
OPEN, KERB, RIM, LOW, FAR, LEAN = 1, 2, 3, 4, 5, 6
ZONE_NAMES = {OPEN: 'open ground', KERB: 'kerb band', RIM: 'puddle rims', LOW: 'steps and seats', FAR: 'far street', LEAN: "lean-to's tiles"}
FOCAL, EYE, HOR = 959.5, 1.41, 615                            # the street's camera (day16d survey): px a metre at depth Z = FOCAL / Z
KERB_M = 0.5                                                  # the kerb band: the road's last half metre against the kerb
RIM_M = 0.2                                                   # a puddle's rim: its last 20 cm (its rafts)
FAR_Z = (15.0, 20.0)                                          # past 15 m no lone pixel (a speck); past 20 m only a film
PETAL = (0.015, 0.012)                                        # a petal (m), drawn at twice its size (the falling ones' rule)
# the low faces the painting shows from above (lower than the eye: under the horizon), as polygons (scene px): the dojo's stone
# step, the bench's seat, Ichiraku's step, the mat before the glazed entrance by the pole
LOWS = {'dojo_step': [(0, 743), (110, 729), (129, 729), (129, 737), (0, 758)],
        'bench_seat': [(350, 658), (382, 658), (382, 665), (350, 665)],
        'ichiraku_step': [(1117, 726), (1162, 726), (1236, 746), (1236, 750), (1196, 750), (1117, 733)],
        'doormat': [(1062, 706), (1114, 706), (1114, 728), (1062, 728)]}
LEAN_BOX = (1236, 262, 1456, 420)                             # the lean-to over Ichiraku and the arcade: its tiles where the snow's
LEAN_TRIM = (8, 6)                                            # sheet lies (assets/snow_lying.webp), less its thickness over them (8 px)
                                                              # and its lip over the gutter (6 px), per column
HANA_LINE = (2.58, 2.78, 15.6, 27.4)                          # the right gutter's water line (X, Z in m): HANA's floating petals
BANDS = {'cars': (-1.3, 1.3)}                                 # (the road's middle, X in m: where the wheels run, the draft's to thin)


def depth(y):
    """The ground's depth (m) at scene row y (the eye 1.41 m over it)."""
    return FOCAL * EYE / np.maximum(np.asarray(y, float) - HOR, 0.5)


def poly(pts):
    from PIL import ImageDraw
    m = Image.new('L', (IW, IH), 0); ImageDraw.Draw(m).polygon(pts, fill=1)
    return np.asarray(m, bool)


def zones():
    """The scene's zones (0 none): where each crop's petals may be kept and by which rule."""
    from scipy import ndimage as nd
    g = SL.ground_mask(); face, ok = SL.kerb_mask(); sf = SL.surfaces((face, ok))
    Z = np.zeros((IH, IW), np.uint8)
    ys = np.arange(IH)[:, None].repeat(IW, 1).astype(float); xs = np.arange(IW)[None, :].repeat(IH, 0).astype(float)
    pxm = FOCAL / depth(ys)                                    # (px a metre across, at the ground's depth on that row)
    Z[g] = OPEN
    # the kerb band: the road within half a metre (across) of a kerb's face, on its row; the kerb's lip and foot
    road = g & (sf == 0); kerbside = face | (g & (sf == 1))
    dx = np.full((IH, IW), 1e9)
    for y in range(HOR + 1, IH):
        k = np.nonzero(kerbside[y])[0]
        if not len(k): continue
        xx = np.arange(IW); j = np.clip(np.searchsorted(k, xx), 1, len(k) - 1)
        dx[y] = np.minimum(np.abs(xx - k[j - 1]), np.abs(xx - k[j]))
    band = road & (dx <= KERB_M * pxm) & (ys >= 640)
    Z[band | ok] = KERB
    # the puddles' rims: within 20 cm of their edge, across (on the row) or in depth (in the column: 1352.9 / Z^2 px a metre)
    w = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'wet.webp')).convert('RGB'))
    pud = np.zeros((IH, IW), bool); pud[600:] = w[..., 2] > 128; pud &= g
    ex = nd.distance_transform_edt(pud, sampling=(1e6, 1)); ey = nd.distance_transform_edt(pud, sampling=(1, 1e6))   # (row-wise, column-wise)
    pym = FOCAL * EYE / depth(ys) ** 2
    rim = pud & ((ex <= RIM_M * pxm) | (ey <= RIM_M * pym))
    Z[rim] = RIM
    # far: past 20 m on the ground (the street's far end, under the cherry): only a film
    Z[g & (depth(ys) > FAR_Z[1])] = FAR
    # the low faces: their polygons, off the ground
    low = np.zeros((IH, IW), bool)
    for p in LOWS.values(): low |= poly(p)
    Z[low] = LOW
    # the lean-to's tiles: the snow's sheet there, less its thickness over them and its lip over the gutter, per column
    s = np.asarray(Image.open(os.path.join(ROOT, 'assets', 'snow_lying.webp')).convert('RGBA'))[:IH, :, 3]
    sheet = (s == 255) | (s == 253); x0, y0, x1, y1 = LEAN_BOX
    for x in range(x0, x1):                                    # (its longest run in the column: not a lamp's cap above it)
        d = np.diff(np.r_[0, sheet[y0:y1, x].astype(int), 0]); st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        if not len(st): continue
        i = int(np.argmax(en - st)); a, b = st[i], en[i]
        if b - a < LEAN_TRIM[0] + LEAN_TRIM[1] + 1: continue
        Z[y0 + a + LEAN_TRIM[0]:y0 + b - LEAN_TRIM[1], x] = LEAN
    for p in SL.RULES['lean']['no']:                           # (the GAME sign under its edge, Ichiraku's sign box's end)
        if isinstance(p, list): Z[poly(p)] = 0
        else: a0, b0, a1, b1 = p; Z[b0:b1, a0:a1] = 0
    # never: the snow's never-touch boxes (his study, Naruto's windows and terrace, the giant screen), HANA's water line
    for a0, b0, a1, b1 in SL.NEVER.values(): Z[b0:b1, a0:a1] = 0
    X0, X1, Z0, Z1 = HANA_LINE
    for y in range(int(HOR + FOCAL * EYE / Z1), int(HOR + FOCAL * EYE / Z0) + 2):
        d = FOCAL * EYE / (y - HOR); Z[y, int(700 + X0 * FOCAL / d):int(np.ceil(700 + X1 * FOCAL / d)) + 1] = 0
    # nor where a comp paints over the ground (the machines, the shops' glass down to the floor): tools/snow_lying.py's rule
    lo, hi = SL.comp_cover(); Z[lo | (hi & (Z != LEAN))] = 0
    return Z


ZONE_COL = {OPEN: (80, 220, 120), KERB: (255, 200, 40), RIM: (60, 200, 255), LOW: (255, 90, 200), FAR: (190, 140, 255), LEAN: (255, 120, 60)}


def masks(d, k=2):
    """The crops (their boxes, names, answer sizes) and the zones over the 14 h input, x k: DIR/crops.png."""
    from PIL import ImageDraw, ImageFont
    os.makedirs(d, exist_ok=True)
    im = np.asarray(Image.open(os.path.join(EDITS, INPUT)).convert('RGB')).astype(float)
    Z = zones(); out = im * 0.55
    for z, c in ZONE_COL.items():
        sel = Z == z; out[sel] = im[sel] * 0.35 + np.array(c) * 0.65
    y0 = 200
    pic = Image.fromarray(np.clip(out[y0:], 0, 255).astype(np.uint8)).resize((IW * k, (IH - y0) * k), Image.NEAREST)
    dr = ImageDraw.Draw(pic)
    try: font = ImageFont.truetype('DejaVuSans.ttf', 22)
    except Exception: font = ImageFont.load_default()
    cols = [(255, 255, 255), (255, 255, 120), (120, 255, 255), (255, 160, 255), (180, 255, 160)]
    for i, (n, ((a0, b0, a1, b1), size)) in enumerate(CROPS.items()):
        c = cols[i % len(cols)]; off = 2 * i
        dr.rectangle([a0 * k + off, (b0 - y0) * k + off, a1 * k - 1 - off, (min(b1, IH) - y0) * k - 1 - off], outline=c, width=3)
        dr.text((a0 * k + 8 + off, (b0 - y0) * k + 6 + off), f'{n} {a1 - a0}x{b1 - b0} -> {size[0]}x{size[1]} ({COST[size]:.2f} $)', fill=c, font=font)
    x = 12
    for z, c in ZONE_COL.items():
        t = f'{ZONE_NAMES[z]} {int((Z == z).sum())} px'
        dr.rectangle([x, 12, x + 22, 34], fill=c); dr.text((x + 30, 10), t, fill=(255, 255, 255), font=font); x += 40 + int(dr.textlength(t, font=font))
    pic.save(os.path.join(d, 'crops.png'))
    print('masks:', os.path.join(d, 'crops.png'))


# ---- bringing a draft down ----
T_LIGHT = 16        # a petal: lighter than the painting by this (luma levels; a wet petal on dark asphalt is 60-120 over it)
T_PINK = (12, 8)    # and pink: R - G at least 12, and 8 more than the painting's own R - G there (not the 止まれ's white, not a lit
                    # reflection's orange that the draft only brightened); to be checked on the drafts (R17), as the snow's T were
K_TONES = {'ground': 4, 'lean': 3}   # tone families: the petal's base, its pink, its pale tip, the wet darker pink (R29)
GLD = 1.0           # the drafts' ground petals lift by each ground light's layer: taken off whole (the street adds it by hour, UG)
UG = 1.8            # a petal under a light: that layer's light on the wet asphalt times this (a wet pale petal's albedo about half
                    # fresh snow's: the snow's 3.3 x 0.55)


def register(name, R=14, scales=(0.985, 0.99, 0.995, 1.0, 1.005, 1.01, 1.015)):
    """tools/snow_lying.py's register(), on this tool's files: the small scale and shift (answer px) that best lay the draft's
    edges on its input's, outside what the draft lightened. Returns the warped draft (answer size) and the transform."""
    from numpy.fft import rfft2, irfft2
    f = files(name)
    inp = np.asarray(Image.open(f['in']).convert('RGB')).astype(float)
    dim = Image.open(f['draft']).convert('RGB')
    H, W = inp.shape[:2]
    if dim.size != (W, H): dim = dim.resize((W, H), Image.LANCZOS)
    li = SL.luma(inp); best = None
    for s in scales:
        cx, cy = W / 2, H / 2
        wd = dim.transform((W, H), Image.AFFINE, (1 / s, 0, cx - cx / s, 0, 1 / s, cy - cy / s), Image.BILINEAR)
        ld = SL.luma(np.asarray(wd).astype(float)); keep = (ld - li) < T_LIGHT
        gi = SL._grad(li) * keep; gd = SL._grad(ld) * keep; gi -= gi.mean(); gd -= gd.mean()
        c = irfft2(rfft2(gi) * np.conj(rfft2(gd)), s=gi.shape)
        sub = np.concatenate([np.concatenate([c[-R:, -R:], c[-R:, :R + 1]], 1), np.concatenate([c[:R + 1, -R:], c[:R + 1, :R + 1]], 1)], 0)
        iy, ix = np.unravel_index(np.argmax(sub), sub.shape); dy, dx = iy - R, ix - R
        sc = sub[iy, ix] / (np.sqrt((gi ** 2).sum() * (gd ** 2).sum()) + 1e-9)
        if best is None or sc > best[0]: best = (sc, s, dx, dy, wd)
    sc, s, dx, dy, wd = best
    d = np.roll(np.asarray(wd).astype(float), (dy, dx), (0, 1))
    if dy > 0: d[:dy] = d[dy:dy + 1]
    if dy < 0: d[dy:] = d[dy - 1:dy]
    if dx > 0: d[:, :dx] = d[:, dx:dx + 1]
    if dx < 0: d[:, dx:] = d[:, dx - 1:dx]
    return d, dict(scale=s, dx=int(dx), dy=int(dy), score=round(float(sc), 3))


def painting(name):
    (x0, y0, x1, y1), _ = CROPS[name]
    im = np.asarray(Image.open(os.path.join(EDITS, INPUT)).convert('RGB')).astype(float)
    return np.concatenate([im, np.repeat(im[-1:], 8, 0)], 0)[y0:y1, x0:x1]


def owner(names, Z):
    """Which crop's petals are kept at each scene pixel: the ground split at x 494 and 962 (the snow's seams), the far street
    under the cherry (x 740-1016) the centre's closer draft, the lean-to its own; a crop with no draft yields to its neighbour."""
    o = np.full((IH, IW), '', object); xx = np.arange(IW)[None, :].repeat(IH, 0); g = (Z > 0) & (Z != LEAN)
    side = np.where(xx < 494, 'groundL', np.where(xx < 962, 'groundM', 'groundR'))
    o[g] = side[g]
    c = (Z == FAR) & (xx >= 740) & (xx < 1016)
    if 'centre' in names: o[c] = 'centre'
    if 'lean' in names: o[Z == LEAN] = 'lean'
    o[~np.isin(o, list(names))] = ''
    return o


def extract(name, own, Z):
    """One crop's petals in scene px: (mask, colours) over the whole scene, and the registration's numbers."""
    from scipy import ndimage as nd
    (x0, y0, x1, y1), size = CROPS[name]
    d, info = register(name)
    Dd = SL.down(d, (x1 - x0, y1 - y0)); P = painting(name)
    h = min(y1, IH) - y0; Dd, P = Dd[:h], P[:h]
    lighter = SL.luma(Dd) - SL.luma(P); rg = Dd[..., 0] - Dd[..., 1]
    m = (lighter >= T_LIGHT) & (rg >= T_PINK[0]) & (rg - (P[..., 0] - P[..., 1]) >= T_PINK[1])
    zz = Z[y0:y0 + h, x0:x1]; m &= (own[y0:y0 + h, x0:x1] == name) & (zz > 0)
    rows = np.arange(y0, y0 + h)[:, None].repeat(x1 - x0, 1)
    dep = np.where(zz == LEAN, 11.0, depth(rows))               # (the lean-to's tiles: about 11 m off, 87 px a metre)
    lab, n = nd.label(m, np.ones((3, 3))); drop = np.zeros(n + 1, bool); film = []
    cnt = {'open_big': 0, 'far_speck': 0, 'film': 0}
    for i, sl in enumerate(nd.find_objects(lab), 1):
        pc = lab[sl] == i; sz = int(pc.sum()); zs = zz[sl][pc]; z = int(np.bincount(zs).argmax()); Zm = float(dep[sl][pc].max())
        L, W = 2 * FOCAL * PETAL[0] / Zm, 2 * FOCAL * PETAL[1] / Zm
        if z == FAR or Zm > FAR_Z[1]:                           # (past 20 m: a film where they pile, never a dot)
            if sz < 4: drop[i] = True; cnt['far_speck'] += 1
            else: film.append(i); cnt['film'] += 1
        elif Zm > FAR_Z[0] and sz < 2: drop[i] = True; cnt['far_speck'] += 1   # (past 15 m: no lone pixel)
        elif z == OPEN and sz > 2 * max(2, int(np.ceil(L)) * int(np.ceil(W))): drop[i] = True; cnt['open_big'] += 1   # (in the open: a petal or two, not a clump)
    m &= ~drop[lab]
    for i in film:                                              # (a film: its piece in its mean colour)
        pc = lab == i; Dd[pc] = Dd[pc].mean(0)
    resid = float(np.abs(Dd - P)[~m & (own[y0:y0 + h, x0:x1] == name)].mean()) if (~m).any() else 0.0
    info.update(cnt, resid=round(resid, 2), px=int(m.sum()))
    M = np.zeros((IH, IW), bool); C = np.zeros((IH, IW, 3))
    M[y0:y0 + h, x0:x1] = m; C[y0:y0 + h, x0:x1] = Dd
    return M, C, info


def build(names=None, verbose=True):
    """All the crops brought down, their tones; returns the scene arrays (cover, colour, ground, over-comps) and the numbers."""
    Z = zones()
    names = names or [n for n in CROPS if os.path.exists(files(n)['draft'])]
    if not names: sys.exit('no draft yet (tools/src/edits/' + PFX + '<crop>_draft.webp): --prepare, then --ask')
    own = owner(names, Z); M = np.zeros((IH, IW), bool); C = np.zeros((IH, IW, 3)); infos = {}
    for n in names:
        m, c, info = extract(n, own, Z); M |= m; C[m] = c[m]; infos[n] = info
        if verbose: print(n, info)
    G = M & (Z != LEAN)                                         # (on the ground and its low faces: lit as the ground, drawn on it)
    for grp, sel in (('ground', G), ('lean', M & ~G)):
        if not sel.any(): continue
        X = C[sel] - (GLD * sum(SL.gl_layers().values())[sel] if grp == 'ground' else 0)
        k = min(K_TONES[grp], len(X))
        cen, lab = SL.kmeans(np.clip(X, 0, 255), k)
        C[sel] = cen[lab]; infos[grp + '_tones'] = [[int(round(v)) for v in c] for c in cen]
    lo, hi = SL.comp_cover(); H = M & hi & ~G                     # (over a comp's sill: drawn over it, alpha 253)
    if verbose: print('petals', int(M.sum()), 'ground', int(G.sum()), 'lean-to', int((M & ~G).sum()), 'over comps', int(H.sum()))
    return M, C, G, H, infos


MARK = '  const HANL_D = '                     # (street.js: the line this tool rewrites)


def write(M, C, G, H, verbose=True):
    """assets/hanami_lying.webp in SNOWL's format (tools/snow_lying.py write()) and the data street.js's HANL draws it by."""
    base, s1, s2, I1, I2 = SL.light(M, C, G)
    A = np.zeros((IH * 2, IW, 4))
    A[:IH, :, :3][M] = base[M]; A[:IH, :, 3][M] = 255; A[:IH, :, 3][G & M] = 254; A[:IH, :, 3][H & M] = 253
    A[IH:, :, 3] = 255
    A[IH:, :, 0][M] = (s1 + 32 * s2)[M]; A[IH:, :, 1][M] = I1[M]; A[IH:, :, 2][M] = I2[M]
    p = os.path.join(ROOT, ASSET); SL.save(A, p)
    assert np.array_equal(SL.load(p), np.clip(np.round(A), 0, 255)), 'the asset does not round-trip'
    hue = SL.source_hues()
    D = {'src': SL.SOURCES, 'hue': [[0, 0, 0]] + [hue[n] for n in SL.SOURCES[1:]], 'ug': UG,
         'up': SL.runs(M & ~G & ~H), 'gr': SL.runs(M & G), 'hi': SL.runs(H), 'v': hashlib.sha1(open(p, 'rb').read()).hexdigest()[:8]}
    js = os.path.join(ROOT, 'assets', 'street.js'); s = open(js, encoding='utf-8').read()
    i = s.find(MARK)
    if i < 0: sys.exit('street.js has no HANL_D line: the asset is written, its tiles are not')
    j = s.index('\n', i)
    row = MARK + json.dumps(D, separators=(',', ':')) + ';   // (tools/hanami_lying.py)'
    open(js, 'w', encoding='utf-8').write(s[:i] + row + s[j:])
    if verbose: print(ASSET, os.path.getsize(p), 'bytes; street.js: HANL_D written,', len(row), 'chars; tile runs', len(D['up']) // 3, len(D['gr']) // 3, len(D['hi']) // 3)
    return D


def preview(M, C, d):
    """The petals as kept (their sky-lit tones, before the street's light), pasted on the 14 h input."""
    os.makedirs(d, exist_ok=True)
    lit = np.asarray(Image.open(os.path.join(EDITS, INPUT)).convert('RGB')).astype(float)
    out = lit.copy(); out[M] = C[M]
    Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8)).save(os.path.join(d, 'hanami_pasted.png'))
    print('preview:', os.path.join(d, 'hanami_pasted.png'))


def main():
    a = sys.argv[1:]
    if a[:1] == ['--prepare']: return prepare('--keep-input' in a)
    if a[:1] == ['--estimate']: return estimate()
    if a[:1] == ['--masks']: return masks(a[1] if len(a) > 1 else os.path.join(tempfile.gettempdir(), 'hanami_lying'))
    if a[:1] == ['--ask']:
        names = a[1:] or [n for n in CROPS if not os.path.exists(files(n)['draft'])]
        bad = [n for n in names if n not in CROPS]
        if bad: sys.exit(f'no such crop: {bad} (crops: {list(CROPS)})')
        if names: estimate(names); ask(names)
        M, C, G, H, infos = build(); write(M, C, G, H)
        preview(M, C, os.path.join(tempfile.gettempdir(), 'hanami_lying'))
        print('next: look at the preview and at the street with ?hanami, object by object (R17); then python3 tools/build_street.py, '
              "street.min.js's ?v= in index.html, and python3 tools/poster.py (the hanami posters, and index.html's switch for them)")
        return
    M, C, G, H, infos = build()
    if a[:1] == ['--preview']: return preview(M, C, a[1] if len(a) > 1 else os.path.join(tempfile.gettempdir(), 'hanami_lying'))
    write(M, C, G, H)


if __name__ == '__main__':
    main()
