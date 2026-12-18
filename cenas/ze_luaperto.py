"""E se a Lua ficasse 10 vezes mais perto? Short 9:16 no motor v12.1.
Uso: python3 cenas/ze_luaperto.py SAIDA [still t...]   (motor em ../motor)"""
import os, sys, math, json, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'motor'))
import numpy as np
import engine as E
from engine import Camera, Part, T, S, Ry, Rx, chain
import estadio as ES
import modelos_fog as MF
from estadio import FX, FZ
from jogador import jogador, bola
from extras import tecnico, taca
import objetos as OB
from objetos import B, RB, E as EL
from colisao import Objeto
import texto3d as TX
import luz as LZ
import camera as CM
import acoes as AC
import sons as SN
import audio as A
from animacao import passada, boca_fala
from ze import ze
import overlay as OV
OV.FB = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
import texto3d as _T3
_T3.FONTES.insert(0, OV.FB)
font = lambda sz: OV.font(sz, OV.FB)
from posfx import bloom, vinheta
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else 'saida_ze'
os.makedirs(OUT, exist_ok=True)
FR = json.load(open(os.path.join(HERE, 'frases_luaperto.json')))
DUR, FPS = FR[-1][2] + 0.15, 30
R = E.Renderer()
ENV = None
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
lerp = lambda a, b, u: np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u


def F(i):                      # início da frase i
    return FR[i][1]


# palavras (estimadas por sílaba dentro de cada frase) para a boca do Zé
PAL = []
for txt, a, b in FR:
    ws = txt.split(); pesos = [max(2, len(w)) for w in ws]; tot = sum(pesos); c = a
    for w, p in zip(ws, pesos):
        d = (b - a - 0.1) * p / tot; PAL.append((w.strip('.,!?:').lower(), c, c + d)); c += d



MOON_DIR = np.array([0.0, 200.0, -220.0]); MOON_C = MOON_DIR
R1 = 10.0
ZX = -1.8
def lua_r(t):
    r = R1
    if t >= F(2):
        r = float(lerp(R1, 2 * R1, ease((t - F(2)) / 0.5)))
    if t >= F(3):
        r = float(lerp(2 * R1, 5 * R1, ease((t - F(3)) / 0.35)))
    if t >= F(4):
        r = float(lerp(5 * R1, 10 * R1, ease((t - F(4)) / 0.3)))
    if t >= F(17):
        r = float(lerp(10 * R1, 8 * R1, ease((t - F(17)) / 1.5)))
    if t >= F(18):
        r = R1
    return r


def mult(t):
    if t < F(2): return None
    if t < F(3): return '2x'
    if t < F(4): return '5x'
    if t < F(6): return '10x'
    return None


def agua(t):
    if t < F(10): return 0.0
    if t < F(11): return 0.9 * ease((t - F(10)) / (F(11) - F(10)))
    if t < F(13): return float(lerp(0.9, 1.8, (t - F(11)) / (F(13) - F(11))))
    if t < F(16): return float(lerp(1.8, 2.6, (t - F(13)) / (F(16) - F(13))))
    if t < F(18): return float(lerp(2.6, 3.4, (t - F(16)) / (F(18) - F(16))))
    if t < F(18) + 0.7: return 3.4 * (1 - ease((t - F(18)) / 0.7))
    return 0.0


def env(t):
    k = 0.0
    if t >= F(14): k = ease((t - F(14)) / 1.2)
    if t >= F(18): k = 0.0
    e = LZ.horario('noite')
    e['amb'] = 0.3 + 0.32 * k; e['dif'] = 0.16 + 0.34 * k; e['shadow_k'] = 0.2 + 0.1 * k
    e['sol'] = tuple(MOON_DIR / np.linalg.norm(MOON_DIR))
    e['tint'] = (150, 170, 255, 0.14)
    e['luzes'] = [LZ.refletor((-14, 22, -10), 0.6 * (1 - 0.7 * k), 60.0), LZ.refletor((14, 22, 10), 0.6 * (1 - 0.7 * k), 60.0)]
    return e


def zeu(t):
    h = agua(t)
    y = max(0.0, h - 1.0)
    if h > 1.0:
        y += 0.06 * math.sin(t * 3.0)
    x, z = ZX, 0.0
    if t < F(1):
        p = dict(armR=2.5, sideR=-0.15, elbowR=0.15, maoR='aponta', armL=0.2, expr='curioso', head_pitch=-0.35)
    elif t < F(4):
        p = dict(armR=2.5, sideR=-0.15, elbowR=0.15, maoR='aponta', armL=0.2, expr='surpreso', head_pitch=-0.45)
    elif t < F(6):
        p = AC.ACOES['susto'](t); p['head_pitch'] = -0.5
    elif t < F(7):                                    # tenta encostar
        k = ease((t - F(6)) / 0.5)
        p = dict(armR=2.9 * k, sideR=-0.1, elbowR=0.1, maoR='aberta', armL=2.9 * k, sideL=-0.1, elbowL=0.1, expr='feliz', head_pitch=-0.5, bob=0.25 * abs(math.sin((t - F(6)) * 7)))
    elif t < F(10):
        p = AC.ACOES['pensar'](t) if t < F(9) else AC.ACOES['susto'](t)
    elif t < F(12):
        p = AC.ACOES['susto'](t)
    elif t < F(18):
        p = dict(armL=1.0 + 0.5 * math.sin(t * 6), armR=1.0 + 0.5 * math.sin(t * 6 + 3), sideL=-0.4, sideR=-0.4, elbowL=0.8, elbowR=0.8, expr='feliz' if t < F(16) else 'panico')
    elif t < F(19):
        p = AC.ACOES['susto'](t)
    else:
        p = dict(armR=1.6, maoR='joinha', elbowR=1.2, expr='feliz')
    yaw = math.pi if (t < F(12) or F(14) <= t < F(15) or F(17) <= t < F(18)) else 0.5
    p['boca'] = boca_fala(PAL, t)
    return (x, y, z), yaw, p


def bola_pos(t):
    h = agua(t)
    p = np.array([ZX + 3.0, 0.11, 2.0])
    if h > 0.11:
        u = max(0.0, t - F(11))
        p = np.array([ZX + 3.0 + 0.4 * u + 0.35 * u * u, h + 0.11 + 0.05 * math.sin(t * 4), 2.0 + 0.5 * u + 0.4 * u * u])
    if t >= F(18):
        p = np.array([ZX + 3.0, 0.11, 2.0])
    return p


def agua_parts(h):
    if h < 0.02:
        return []
    return [Part(E.box(1, 1, 1, '#2F8FE0'), chain(T(0, h / 2, 0), S(150, h, 110)), alpha=0.5, shadow=False, double=True)]


def partes(t, cam):
    ps = list(ES.estadio(mandante='flamengo', visitante='cruzeiro', modo='noite', redes=False))
    ES.animar_torcida(t, 'pulando' if F(4) <= t < F(6) else 'parada', 1.0)
    ps += ES.gol_rede(+1) + ES.gol_rede(-1)
    ps += MF.lua(tuple(MOON_C), lua_r(t), unlit=True)
    ps += MF.estrelas(cam.pos)
    (x, y, z), yaw, pose = zeu(t)
    ps += ze(x, y, z, yaw, pose, t=t)
    h = agua(t)
    if F(12) <= t < F(18) + 0.3:
        u = ease((t - F(12)) / 0.3); esc = u * (1 + 0.25 * math.sin(math.pi * min(1.0, (t - F(12)) / 0.3)))
        m, M, _ = OB.TR(0.5, 0.15, '#E53935', (0, 0, 0))
        ps.append(Part(m, chain(T(x, y + 0.95, z), S(max(esc, 0.01))), shadow=False))
    ps += bola((*bola_pos(t),), giro=t * 3)
    ps += agua_parts(h)
    return ps


def PL(a, b, p0, o0, p1, o1, fov=70): return (a, b, np.array(p0, float), np.array(o0, float), np.array(p1, float), np.array(o1, float), fov)


ZH = 1.2
PLANOS = [
    PL(F(0), F(1), (0.0, 1.2, 6.5), (-0.6, 13.0, -8), (-0.2, 1.2, 6.0), (-0.6, 13.4, -8), 90),
    PL(F(1), F(2), (0.5, 1.2, 6.5), (0, 9.5, -8), (0.3, 1.2, 6), (0, 10, -8), 75),
    PL(F(2), F(3), (0.5, 1.2, 6.5), (0, 10.5, -8), (0.3, 1.2, 6), (0, 11, -8), 76),
    PL(F(3), F(4), (-2.5, 1.0, 6.0), (0, 11, -8), (-2.0, 1.0, 5.5), (0, 11.5, -8), 78),
    PL(F(4), F(5), (3.0, 0.5, 5.0), (0, 12, -8), (2.5, 0.5, 4.5), (0, 13, -8), 84),
    PL(F(5), F(6), (-1.5, 0.3, 4.0), (0, 16, -8), (-1.0, 0.3, 3.5), (0, 20, -8), 90),
    PL(F(6), F(7), (0.4, 0.8, 3.2), (ZX, 3.0, -0.5), (0.0, 0.8, 2.8), (ZX, 3.5, -0.5), 75),
    PL(F(7), F(8), (24, 5, 24), (0, 14, -10), (22, 5, 22), (0, 15, -10), 75),
    PL(F(8), F(9), (0, 1.2, 8), (0, 6, -2), (0, 1.2, 6.5), (0, 4, -2), 72),
    PL(F(9), F(10), (14, 4, 14), (0, 2, 0), (12, 3.5, 12), (0, 2, 0), 62),
    PL(F(10), F(11), (8, 2.0, 7), (0, 1.0, 0), (7, 2.2, 6.5), (0, 1.2, 0), 62),
    PL(F(11), F(12), (30, 14, 26), (0, 1, 0), (26, 12, 22), (0, 1, 0), 62),
    PL(F(12), F(13), (3.5, 2.6, 4.0), (0, 2.0, 0), (3.0, 3.0, 3.5), (0, 2.2, 0), 62),
    PL(F(13), F(14), (8, 4.5, 9), (5, 2.5, 4), (12, 5.5, 14), (9, 2.5, 7), 62),
    PL(F(14), F(15), (-0.5, 2.5, 7), (0, 11, -8), (-0.5, 3.0, 6.5), (0, 12, -8), 80),
    PL(F(15), F(16), (6, 4.5, 7), (0, 2.5, 0), (5, 4.8, 6), (0, 2.8, 0), 66),
    PL(F(16), F(17), (3.5, 5.0, 4.5), (0, 4.0, 0), (3.0, 5.2, 4.0), (0, 4.2, 0), 62),
    PL(F(17), F(18), (0, 5.5, 8), (0, 12, -8), (0, 5.5, 7.5), (0, 13, -8), 80),
    PL(F(18), F(19), (6, 1.5, 5), (0, 8, -6), (5.5, 1.4, 4.5), (0, 8, -6), 78),
    PL(F(19), F(20), (ZX + 2.0, 1.4, 4.0), (ZX, 1.2, 0), (ZX + 1.7, 1.4, 3.5), (ZX, 1.3, 0), 60),
    PL(F(20), 999, (ZX + 2.0, 1.4, 4.0), (ZX, 1.3, 0), (ZX + 1.7, 1.4, 3.5), (ZX, 1.35, 0), 60),
]
TREM = [(F(4), 0.14), (F(5), 0.08), (F(18), 0.12), (F(10), 0.05)]


def camera(t):
    for a, b, p0, o0, p1, o1, fov in PLANOS:
        if a <= t < b:
            u = ease((t - a) / (b - a)); p, o = lerp(p0, p1, u), lerp(o0, o1, u)
            if a == F(12):
                zp = np.array(zeu(t)[0]); p = zp + [3.2, 2.6, 3.6]; o = zp + [0, 1.0, 0]
            if a == F(13):
                bp = bola_pos(t); p = bp + [5, 3.0, 6]; o = bp + [0, 0.4, 0]
            for tt, f in TREM:
                p = p + CM.tremor(t, tt, f)
            p = np.array(p, float)
            if p[1] < agua(t) + 0.5:
                p[1] = agua(t) + 0.6
            return Camera(tuple(p), tuple(o), fov=fov)
    return Camera((2.0, 1.4, 4.0), (0, 1.3, 0), fov=60)


# ================================================================ legendas
AMARELO, BRANCO, TINTA = (242, 194, 48), (255, 255, 255), (20, 20, 24)
LEG = [(0, 'E SE A LUA FICASSE *10 VEZES* MAIS PERTO?'), (1, 'HOJE ELA É *BEM PEQUENA*'), (2, 'AGORA: *DUAS VEZES* MAIOR'), (3, '*CINCO* VEZES!'),
       (4, '*DEZ* VEZES!'), (5, 'ELA COBRE O *CÉU INTEIRO*'), (6, 'PARECE QUE DÁ PRA *ENCOSTAR*'), (7, 'MAS AINDA FICA A *38 MIL KM*'),
       (8, 'O PERIGO É OUTRO: *A ÁGUA*'), (9, 'O PUXÃO NO MAR: *1000 VEZES* MAIS FORTE'), (10, 'A ÁGUA *SOBE*, SOBE, SOBE'), (11, 'O ESTÁDIO VIRA *PISCINA*'),
       (12, 'O ZÉ BOIA DE *BOIA*'), (13, 'E A *BOLA* FOI EMBORA'), (14, 'À NOITE: *100 VEZES* MAIS LUZ'), (15, 'DÁ PRA JOGAR *SEM REFLETOR*'),
       (16, 'E A ÁGUA *AINDA SOBE*'), (17, 'AINDA BEM QUE ELA FICA *LÁ LONGE*'), (19, 'ELA VOLTOU PRO LUGAR'),
       (20, 'COMENTA: QUER A LUA *MAIS PERTO*?')]


def _linhas(txt, f, d, maxw=620):
    out, cur = [], ''
    for w in txt.split():
        tst = (cur + ' ' + w).strip()
        if d.textlength(tst.replace('*', ''), font=f) > maxw and cur:
            out.append(cur); cur = w
        else:
            cur = tst
    return out + [cur]


def legenda(im, txt, idade, y=900, tam=64):
    s = 1.0 + 0.18 * math.sin(math.pi * min(1.0, idade / 0.22)) * (1 - min(1.0, idade / 0.22)) if idade < 0.22 else 1.0
    f = font(int(tam * s)); d = ImageDraw.Draw(im)
    linhas = _linhas(txt, f, d); alt = tam * 1.18; y0 = y - alt * len(linhas) / 2
    am = False
    for i, ln in enumerate(linhas):
        partes_ = []
        for pedaco in ln.split('*'):
            partes_.append((pedaco, am)); am = not am
        am = partes_[-1][1] if False else am
        # 'am' acabou invertido pelo número de '*' da linha; ok para destaque que fecha na mesma linha
        largura = sum(d.textlength(p, font=f) for p, _ in partes_)
        x = (720 - largura) / 2
        for p, a in partes_:
            d.text((x, y0 + i * alt), p, font=f, fill=AMARELO if a else BRANCO, stroke_width=7, stroke_fill=TINTA)
            x += d.textlength(p, font=f)


def overlays(img, t):
    im = Image.fromarray(img)
    for i, txt in LEG:
        a = FR[i][1]; b = FR[i + 1][1] if i + 1 < len(FR) else DUR
        if a <= t < b:
            legenda(im, txt, t - a, y=(270 if i in (0, 20) else 1010), tam=(84 if i in (0, 20) else 64))
    d = ImageDraw.Draw(im)
    m = mult(t)
    if m:
        idade = t - {'2x': F(2), '5x': F(3), '10x': F(4)}[m]
        s = 1.0 + 0.25 * max(0.0, 1 - idade / 0.3)
        f = font(int((200 if m == '10x' else 150) * s)); w = d.textlength(m, font=f)
        d.text(((720 - w) / 2, 150), m, font=f, fill=AMARELO, stroke_width=10, stroke_fill=TINTA)
    if F(7) <= t < F(8):
        f = font(96); txt = '38.000 KM'; w = d.textlength(txt, font=f)
        d.text(((720 - w) / 2, 200), txt, font=f, fill=BRANCO, stroke_width=9, stroke_fill=TINTA)
    if F(18) <= t < F(18) + 0.9:
        f = font(190); w = d.textlength('POF!', font=f)
        d.text(((720 - w) / 2, 300), 'POF!', font=f, fill=(255, 255, 255), stroke_width=12, stroke_fill=TINTA)
    return np.asarray(im)


def quadro(t):
    cam = camera(t)
    img = R.finish(R.render(partes(t, cam), cam, env(t)))
    img = vinheta(bloom(img, limiar=205, forca=0.35), 0.2)
    return overlays(img, t)


# ================================================================ som
def trilha():
    ev = [(F(2), 'whoosh', -8), (F(3), 'whoosh', -6), (F(4), 'whoosh', -4), (F(4) + 0.3, 'tombo', -2), (F(5), 'boing', -8),
          (F(6), 'pop', -8), (F(8), 'whoosh', -10), (F(10), 'whoosh', -8), (F(11), 'whoosh', -10), (F(12), 'pop', -4), (F(12) + 0.1, 'boing', -8),
          (F(13), 'whoosh', -10), (F(14), 'whoosh', -10), (F(15), 'pop', -10), (F(16), 'susto', -12), (F(18), 'pop', -3), (F(18) + 0.3, 'tombo', -3),
          (F(19), 'whoosh', -12)]
    for i, _ in LEG:
        ev.append((FR[i][1], 'whoosh', -28))
    x = SN.trilha(ev, DUR, ambientes=['noite'], db_ambiente=-24, musica=-26)
    return SN.salvar_wav(x, os.path.join(OUT, 'som.wav'))


def mixar():
    import soundfile as sf
    v, sr = sf.read(os.path.join(HERE, 'voz_luaperto.wav')); v = v.astype(np.float32)
    s, ssr = sf.read(os.path.join(OUT, 'som.wav'))
    import scipy.signal as sg
    if ssr != sr:
        s = sg.resample_poly(s, sr, ssr)
    n = int(DUR * sr)
    V = np.zeros(n, np.float32); V[:min(n, len(v))] = v[:n] / (np.max(np.abs(v)) + 1e-6) * 0.85
    S_ = np.zeros(n, np.float32); S_[:min(n, len(s))] = s[:n]
    en = np.abs(V); k = int(sr * 0.15); en = np.convolve(en, np.ones(k) / k, 'same'); duck = 1 - 0.55 * np.clip(en * 4, 0, 1)
    m = V + S_ * 0.8 * duck
    sf.write(os.path.join(OUT, 'mix.wav'), np.clip(m, -1, 1), sr)
    return os.path.join(OUT, 'mix.wav')


# ================================================================ render
def trecho(a, b, arq):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '720x1280', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', arq + '.tmp.mp4'], stdin=subprocess.PIPE)
    for k in range(a, b):
        ff.stdin.write(quadro(k / FPS).tobytes())
    ff.stdin.close(); ff.wait(); os.replace(arq + '.tmp.mp4', arq)


def tudo():
    n = int(DUR * FPS); N = 4; cortes = [n * i // N for i in range(N + 1)]
    tmp = os.path.join(OUT, '_partes'); os.makedirs(tmp, exist_ok=True)
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), OUT, '_trecho', str(cortes[i]), str(cortes[i + 1]), os.path.join(tmp, f'p{i}.mp4')]) for i in range(N)]
    wav = trilha()
    for p in ps:
        assert p.wait() == 0
    lst = os.path.join(tmp, 'lista.txt')
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(os.path.join(tmp, f'p{i}.mp4'))}'\n" for i in range(N)))
    sem = os.path.join(tmp, 'video.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', sem], check=True)
    mx = mixar()
    final = os.path.join(OUT, 'ze_luaperto.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', sem, '-i', mx, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-ac', '1',
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-t', f'{DUR:.2f}', final], check=True)
    print(final)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[2] == '_trecho':
        trecho(int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    elif len(sys.argv) > 2 and sys.argv[2] == 'still':
        ims = [Image.fromarray(quadro(float(t))).resize((360, 640)) for t in sys.argv[3:]]
        f = Image.new('RGB', (360 * len(ims), 640))
        for i, im in enumerate(ims):
            f.paste(im, (360 * i, 0))
        f.save(os.path.join(OUT, 'stills.jpg'), quality=85)
    else:
        tudo()
