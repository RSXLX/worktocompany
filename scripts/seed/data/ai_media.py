"""智能助手演示数据用的图片、短片和配乐：全部由脚本画出来、算出来，不引用外部素材。

一个画面是一串图形（Scene）。同一串图形可以写成 SVG 当图片用，也可以逐帧上色编成 MP4。
编码只用两种宏块：变化的方块直接存原始像素（I_PCM），没变的跳过（P_Skip），不需要编码库，文件也不大。
"""
import io
import math
import struct
import wave

GREEN, CREAM, WOOD, INK, CORAL, SKY = '#2F5D50', '#F4EEE2', '#B98B5E', '#26322E', '#D9775B', '#BFD5DC'
FONT = "'PingFang SC','Microsoft YaHei','Noto Sans CJK SC',sans-serif"


# ==================== 画面 ====================

def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, part):
    """两种颜色之间的过渡色。"""
    return '#' + ''.join(f'{round(x + (y - x) * part):02X}' for x, y in zip(_rgb(a), _rgb(b)))


def _yuv(color):
    r, g, b = (value / 255 for value in _rgb(color))
    return (round(16 + 65.481 * r + 128.553 * g + 24.966 * b), round(128 - 37.797 * r - 74.203 * g + 112 * b),
            round(128 + 112 * r - 93.786 * g - 18.214 * b))


class Scene:
    """一个画面：先画的在下面。坐标固定，输出时按需要的大小缩放。"""

    def __init__(self, width=960, height=540):
        self.width, self.height, self.shapes = width, height, []

    def sky(self, top, bottom, y=0, height=None, x=0, width=None):
        self.shapes.append(('sky', x, y, width or self.width, height or self.height - y, top, bottom))

    def rect(self, x, y, width, height, color, radius=0):
        self.shapes.append(('rect', x, y, width, height, color, min(radius, width / 2, height / 2)))

    def circle(self, x, y, radius, color):
        self.shapes.append(('rect', x - radius, y - radius, radius * 2, radius * 2, color, radius))

    def poly(self, points, color):
        self.shapes.append(('poly', points, color))

    def line(self, x1, y1, x2, y2, width, color):
        long = math.hypot(x2 - x1, y2 - y1) or 1
        dx, dy = (y1 - y2) / long * width / 2, (x2 - x1) / long * width / 2
        self.poly([(x1 + dx, y1 + dy), (x2 + dx, y2 + dy), (x2 - dx, y2 - dy), (x1 - dx, y1 - dy)], color)

    def text(self, x, y, value, size, color=INK, anchor='start', bold=False):
        """文字只出现在图片里，短片不画字。"""
        self.shapes.append(('text', x, y, value, size, color, anchor, bold))

    def svg(self):
        body, defs = [], []
        for shape in self.shapes:
            kind = shape[0]
            if kind == 'sky':
                _, x, y, width, height, top, bottom = shape
                defs.append(f'<linearGradient id="g{len(defs)}" x2="0" y2="1"><stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient>')
                body.append(f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" fill="url(#g{len(defs) - 1})"/>')
            elif kind == 'rect':
                _, x, y, width, height, color, radius = shape
                body.append(f'<rect x="{x:.5g}" y="{y:.5g}" width="{width:.5g}" height="{height:.5g}" fill="{color}"' + (f' rx="{radius:.5g}"' if radius else '') + '/>')
            elif kind == 'poly':
                body.append('<path d="M' + 'L'.join(f'{x:.5g} {y:.5g}' for x, y in shape[1]) + f'Z" fill="{shape[2]}"/>')
            else:
                _, x, y, value, size, color, anchor, bold = shape
                value = value.replace('&', '&amp;').replace('<', '&lt;')
                body.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{color}" text-anchor="{anchor}"' + (' font-weight="600"' if bold else '') + f'>{value}</text>')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height}" width="{self.width}" height="{self.height}" '
                f'font-family="{FONT}"><defs>{"".join(defs)}</defs>{"".join(body)}</svg>')

    def _spans(self, shape, y):
        """图形在第 y 行占的区间。"""
        if shape[0] == 'rect':
            _, left, top, width, height, _, radius = shape
            if not top <= y < top + height:
                return
            edge = max(top + radius - y, y - (top + height - radius), 0)
            cut = radius - math.sqrt(max(radius * radius - edge * edge, 0)) if edge else 0
            yield left + cut, left + width - cut
        elif shape[0] == 'poly':
            points = shape[1]
            cross = sorted(x1 + (y - y1) * (x2 - x1) / (y2 - y1) for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]) if (y1 <= y) != (y2 <= y))
            yield from zip(cross[::2], cross[1::2])

    def planes(self, width, height):
        """上色成亮度和两个色度平面；色度宽高各减半。"""
        scale = self.width / width
        found = []
        for plane, step in ((0, 1), (1, 2), (2, 2)):
            wide, high = width // step, height // step
            data = bytearray(wide * high)
            for shape in self.shapes:
                if shape[0] == 'text':
                    continue
                if shape[0] == 'sky':
                    _, x, top, full, tall, first, last = shape
                    begin, end = max(0, round(x / scale / step)), min(wide, round((x + full) / scale / step))
                    first, last = _yuv(first)[plane], _yuv(last)[plane]
                    for row in range(max(0, int(top / scale / step)), min(high, math.ceil((top + tall) / scale / step))):
                        part = min(max(((row + 0.5) * scale * step - top) / tall, 0), 1)
                        data[row * wide + begin:row * wide + end] = bytes((round(first + (last - first) * part),)) * (end - begin)
                    continue
                value = bytes((_yuv(shape[5] if shape[0] == 'rect' else shape[2])[plane],))
                ys = (shape[2], shape[2] + shape[4]) if shape[0] == 'rect' else (min(p[1] for p in shape[1]), max(p[1] for p in shape[1]))
                for row in range(max(0, int(ys[0] / scale / step)), min(high, math.ceil(ys[1] / scale / step))):
                    for left, right in self._spans(shape, (row + 0.5) * scale * step):
                        begin, end = max(0, round(left / scale / step)), min(wide, round(right / scale / step))
                        if end > begin:
                            data[row * wide + begin:row * wide + end] = value * (end - begin)
            found.append(bytes(data))
        return found


# ==================== 短片 ====================

class _Bits:
    """按位写入，ue 是 H.264 的无符号指数哥伦布编码。"""

    def __init__(self):
        self.value, self.left, self.out = 0, 0, bytearray()

    def u(self, count, value):
        self.value, self.left = self.value << count | value, self.left + count
        while self.left >= 8:
            self.left -= 8
            self.out.append(self.value >> self.left & 255)
        self.value &= (1 << self.left) - 1

    def ue(self, *values):
        for value in values:
            self.u(2 * (value + 1).bit_length() - 1, value + 1)

    def align(self):
        if self.left:
            self.u(8 - self.left, 0)

    def nal(self, head):
        self.u(1, 1)
        self.align()
        out, zeros = bytearray((head,)), 0
        if b'\0\0' not in self.out:
            return bytes(out + self.out)
        for byte in self.out:  # 防止数据里出现起始码
            if zeros >= 2 and byte <= 3:
                out.append(3)
                zeros = 0
            out.append(byte)
            zeros = zeros + 1 if byte == 0 else 0
        return bytes(out)


def _box(name, *parts):
    body = b''.join(parts)
    return struct.pack('>I4s', len(body) + 8, name) + body


def mp4(frames, fps=8, width=480, height=270):
    """把一串画面编成 MP4，可以直接在浏览器里播放。"""
    across, down = (width + 15) // 16, (height + 15) // 16
    wide, high = across * 16, down * 16
    head = _Bits()  # 序列参数：Baseline，只参考前一帧
    head.u(24, 66 << 16 | 0xC0 << 8 | 30)
    head.ue(0, 4, 2, 1)
    head.u(1, 0)
    head.ue(across - 1, down - 1)
    head.u(3, 0b111)
    head.ue(0, (wide - width) // 2, 0, (high - height) // 2)
    head.u(1, 0)
    sps = head.nal(0x67)
    head = _Bits()  # 图像参数
    head.ue(0, 0)
    head.u(2, 0)
    head.ue(0, 0, 0)
    head.u(3, 0)
    head.ue(0, 0, 0)
    head.u(3, 0b100)
    pps = head.nal(0x68)

    def block(planes, column, row):
        luma, blue, red = planes
        start, half = row * 16 * wide + column * 16, row * 8 * (wide // 2) + column * 8
        return b''.join([luma[start + i * wide:start + i * wide + 16] for i in range(16)]
                        + [plane[half + i * (wide // 2):half + i * (wide // 2) + 8] for plane in (blue, red) for i in range(8)])

    samples, before = [], None
    for number, scene in enumerate(frames):
        planes = scene.planes(wide, high)
        bits = _Bits()
        bits.ue(0, 5 if number else 7, 0)
        bits.u(8, number % 256)
        if number:
            bits.u(3, 0)
        else:
            bits.ue(0)
            bits.u(2, 0)
        bits.ue(0, 1)
        skipped = 0
        for row in range(down):
            if number and all(plane[row * size:(row + 1) * size] == old[row * size:(row + 1) * size]
                              for plane, old, size in zip(planes, before, (wide * 16, wide * 4, wide * 4))):
                skipped += across
                continue
            for column in range(across):
                data = block(planes, column, row)
                if number:
                    if data == block(before, column, row):
                        skipped += 1
                        continue
                    bits.ue(skipped)
                    skipped = 0
                bits.ue(30 if number else 25)
                bits.align()
                bits.out += data
        if skipped:
            bits.ue(skipped)
        unit = bits.nal(0x41 if number else 0x65)
        samples.append(struct.pack('>I', len(unit)) + unit)
        before = planes

    count, total = len(samples), len(samples) * 1000 // fps
    matrix = struct.pack('>9I', 65536, 0, 0, 0, 65536, 0, 0, 0, 1 << 30)
    entry = _box(b'avc1', bytes(6), struct.pack('>H16x2H2I4xH32x2H', 1, width, height, 72 << 16, 72 << 16, 1, 24, 65535),
                 _box(b'avcC', bytes((1,)) + sps[1:4] + b'\xff\xe1' + struct.pack('>H', len(sps)) + sps + b'\x01' + struct.pack('>H', len(pps)) + pps))

    def moov(offset):
        table = _box(b'stbl', _box(b'stsd', struct.pack('>2I', 0, 1), entry), _box(b'stts', struct.pack('>4I', 0, 1, count, 1)),
                     _box(b'stss', struct.pack('>3I', 0, 1, 1)), _box(b'stsc', struct.pack('>5I', 0, 1, 1, count, 1)),
                     _box(b'stsz', struct.pack(f'>3I{count}I', 0, 0, count, *map(len, samples))), _box(b'stco', struct.pack('>3I', 0, 1, offset)))
        media = _box(b'mdia', _box(b'mdhd', struct.pack('>5I2H', 0, 0, 0, fps, count, 0x55C4, 0)),
                     _box(b'hdlr', struct.pack('>2I4s12x', 0, 0, b'vide'), b'video\0'),
                     _box(b'minf', _box(b'vmhd', struct.pack('>I8x', 1)), _box(b'dinf', _box(b'dref', struct.pack('>2I', 0, 1), _box(b'url ', struct.pack('>I', 1)))), table))
        track = _box(b'trak', _box(b'tkhd', struct.pack('>6I8x4H', 3, 0, 0, 1, 0, total, 0, 0, 0, 0), matrix, struct.pack('>2I', width << 16, height << 16)), media)
        return _box(b'moov', _box(b'mvhd', struct.pack('>5IIH10x', 0, 0, 0, 1000, total, 65536, 256), matrix, bytes(24), struct.pack('>I', 2)), track)

    kind = _box(b'ftyp', b'isom', struct.pack('>I', 512), b'isomiso2avc1mp41')
    size = len(kind) + len(moov(0)) + 8
    return kind + moov(size) + _box(b'mdat', *samples)


def clip(draw, seconds=5, fps=8):
    """draw(0～1) 画出某一刻的画面。"""
    count = seconds * fps
    return mp4([draw(index / (count - 1)) for index in range(count)], fps)


# ==================== 配乐 ====================

def tune(chords, beat=0.5, rate=11025, soft=0.5):
    """每个和弦四拍：长音铺底，分解和弦在上面走。返回 WAV 内容和秒数。音高用 MIDI 编号。"""
    step, seconds = int(beat * rate), len(chords) * beat * 4
    total = [0.0] * int(seconds * rate)
    for index, chord in enumerate(chords):
        start, long = index * step * 4, step * 4
        for note in chord:  # 铺底
            turn = 2 * math.pi * 440 * 2 ** ((note - 69) / 12) / rate
            for i in range(long):
                fade = min(i / (long * 0.2), (long - i) / (long * 0.2), 1)
                total[start + i] += soft * 0.16 * fade * math.sin(turn * i)
        for beat_index in range(8):  # 分解和弦，半拍一个音
            note = chord[(beat_index * 2 + index) % len(chord)] + (12 if beat_index % 4 else 24)
            turn, begin = 2 * math.pi * 440 * 2 ** ((note - 69) / 12) / rate, start + beat_index * step // 2
            for i in range(min(step, len(total) - begin)):
                total[begin + i] += 0.22 * math.exp(-5 * i / step) * (math.sin(turn * i) + 0.3 * math.sin(2 * turn * i))
    edge = rate  # 首尾各淡化一秒
    peak = max(map(abs, total)) or 1
    data = bytearray()
    for i, value in enumerate(total):
        data += struct.pack('<h', int(value / peak * 26000 * min(i / edge, (len(total) - i) / edge, 1)))
    out = io.BytesIO()
    with wave.open(out, 'wb') as file:
        file.setparams((1, 2, rate, 0, 'NONE', ''))
        file.writeframes(bytes(data))
    return out.getvalue(), seconds


# ==================== 场景 ====================

def _plant(s, x, y, size=1.0):
    for angle in (-60, -35, -12, 14, 38, 62):
        a, long = math.radians(angle), 120 * size
        tip = (x + math.sin(a) * long, y - math.cos(a) * long)
        s.poly([(x, y), (x + math.sin(a - 0.24) * long * 0.6, y - math.cos(a - 0.24) * long * 0.6), tip,
                (x + math.sin(a + 0.24) * long * 0.6, y - math.cos(a + 0.24) * long * 0.6)], mix(GREEN, '#7FA58F', abs(angle) / 70))
    s.poly([(x - 34 * size, y - 6), (x + 34 * size, y - 6), (x + 25 * size, y + 56 * size), (x - 25 * size, y + 56 * size)], '#E9DCC6')


def _person(s, x, y, size, clothes, hair='#3A2E28', step=0.0):
    """走路的人：只有轮廓，没有五官。step 是迈步的相位。"""
    swing = math.sin(step) * 16 * size
    s.line(x, y - 62 * size, x - swing, y, 13 * size, INK)
    s.line(x, y - 62 * size, x + swing, y, 13 * size, INK)
    s.rect(x - 21 * size, y - 134 * size, 42 * size, 80 * size, clothes, 16 * size)
    s.line(x - 14 * size, y - 120 * size, x - 14 * size - swing, y - 74 * size, 10 * size, mix(clothes, INK, 0.2))
    s.circle(x, y - 154 * size, 18 * size, '#E8C3A0')
    s.rect(x - 19 * size, y - 175 * size, 38 * size, 21 * size, hair, 10 * size)


def door(t=0.0, busy=None):
    """会议室门口的电子纸门牌；后半段从占用变成空闲。"""
    s, busy = Scene(), t < 0.5 if busy is None else busy
    s.sky('#F7F2E8', '#EBE2D2')
    s.poly([(0, 0), (150 + 160 * t, 0), (40 + 160 * t, 466), (0, 466)], '#FCF8EF')
    s.rect(0, 466, 960, 74, '#CDBFA6')
    s.rect(0, 458, 960, 8, '#DDD2BE')
    s.rect(560, 84, 256, 374, '#8C6A4A', 5)
    s.rect(574, 98, 228, 360, WOOD, 3)
    s.rect(640, 136, 96, 170, '#DCE7E3', 6)
    s.poly([(640, 236), (736, 176), (736, 206), (640, 266)], '#EEF5F2')
    s.rect(588, 292, 12, 52, '#5E4630', 6)
    s.rect(318, 186, 182, 130, mix('#EBE2D2', INK, 0.18), 14)
    s.rect(314, 180, 182, 130, GREEN, 14)
    s.rect(324, 190, 162, 110, '#FFFFFF', 7)
    s.rect(338, 204, 66, 14, INK, 3)
    s.rect(338, 232, 112, 8, '#AEB8B3', 4)
    s.rect(338, 248, 84, 8, '#AEB8B3', 4)
    s.rect(338, 270, 56, 18, CORAL if busy else '#5E9C82', 9)
    _plant(s, 180, 402)
    return s


def room(t=0.0, night=False):
    """傍晚的会议室；后段散会，投影和灯依次关闭。"""
    s, dark = Scene(), 0.5 if night or t > 0.8 else 0.0
    on = not night and t < 0.55

    def c(color):
        return mix(color, '#1B2A33', dark)

    s.sky(c('#EFE9DE'), c('#E2D9C9'))
    s.sky(c('#F0B98D'), c('#F7E3C4'), 70, 230, 70, 560)
    for x, height, color in ((70, 90, '#8FA6A8'), (128, 142, '#7C9699'), (190, 104, '#9DB1B1'), (250, 168, '#6E8A8E'), (322, 120, '#8FA6A8'), (398, 150, '#7C9699'), (470, 96, '#9DB1B1'), (536, 130, '#82999C')):
        s.rect(x, 300 - height, 64 if x < 560 else 60, height, c(color))
    s.rect(566, 170, 64, 130, c('#8FA6A8'))
    for x in (66, 254, 442, 626):
        s.rect(x, 64, 8, 242, c('#FFFFFF'))
    s.rect(66, 64, 568, 8, c('#FFFFFF'))
    s.rect(66, 300, 568, 10, c('#FFFFFF'))
    s.rect(0, 400, 960, 140, c('#C9B89C'))
    s.rect(700, 110, 208, 128, c(INK), 6)
    if on:
        s.rect(708, 118, 192, 112, '#F2F7F4', 3)
        for index, height in enumerate((28, 44, 36, 62, 78)):
            s.rect(728 + index * 32, 214 - height, 20, height, GREEN if index == 4 else '#A9C4B8', 2)
    for x in (180, 480):
        s.rect(x, 0, 160, 14, '#FFF3CF' if not dark else c('#8A8A80'), 6)
    for x in (190, 330, 470, 610):
        s.rect(x, 340, 74, 92, c(GREEN), 16)
    s.poly([(150, 408), (720, 408), (800, 462), (90, 462)], c('#A87C52'))
    s.rect(90, 462, 710, 14, c('#8C6A4A'))
    for x in (150, 720):
        s.rect(x, 476, 16, 64, c('#6F5338'))
    for x in (250, 420, 590):
        s.poly([(x, 424), (x + 60, 424), (x + 66, 446), (x - 6, 446)], c('#F7F4EC'))
    _plant(s, 880, 440, 0.9)
    return s


def cold(t=0.0):
    """冷库货架和前面的温湿度传感器；指示灯隔一会儿亮一下，刻度慢慢回落。"""
    s = Scene()
    s.sky('#E3EDF2', '#BACFDA')
    for level in range(3):
        top = 60 + level * 150
        for index in range(7):
            width, height = (96, 118, 84, 104, 92, 120, 88)[(index + level * 3) % 7], (92, 74, 108, 84)[(index * 2 + level) % 4]
            s.rect(20 + index * 136, top + 112 - height, width, height, ('#8FB0C2', '#F3F7F9', '#A9C5D3', '#7A9DB1', '#DCE8EE')[(index * 3 + level) % 5], 3)
            s.rect(20 + index * 136, top + 122 - height, width, 6, '#6F8FA1')
        s.rect(0, top + 112, 960, 12, '#5D7A8A')
    for x in (0, 470, 944):
        s.rect(x, 0, 16, 540, '#4E6878')
    s.rect(368, 178, 236, 290, '#9FB7C4', 34)
    s.rect(360, 168, 236, 290, '#FFFFFF', 34)
    s.rect(388, 198, 180, 112, '#E4EDEA', 14)
    s.text(478, 268, '-18.2°C', 40, INK, 'middle', True)
    s.text(478, 296, '62 %RH', 18, '#5D7A8A', 'middle')
    for index in range(9):
        s.rect(404 + index * 17, 336, 9, 34, '#3C7F9E' if index < 7 - round(3 * t) else '#D5E1E7', 4)
    s.circle(478, 412, 13, '#5BB98C' if int(t * 20) % 5 == 0 else '#DDE7E3')
    return s


def lake(t=0.4):
    """清晨的湖：太阳升起，雾慢慢散开。整片颜色只变一次，免得每帧都要重存。"""
    s, tone = Scene(), 0.35 if t < 0.55 else 0.8
    s.sky(mix('#7F9DB0', '#A9CBD6', tone), mix('#E9C7A8', '#FBEBCF', tone), 0, 330)
    s.circle(640, 322 - 210 * t, 40, mix('#F3A071', '#FFF1C9', tone))
    s.poly([(0, 330), (0, 232), (110, 178), (220, 238), (330, 150), (470, 250), (600, 196), (730, 262), (850, 190), (960, 236), (960, 330)], mix('#8AA3B0', '#9DBAC1', tone))
    s.poly([(0, 330), (0, 284), (150, 250), (300, 296), (450, 262), (640, 304), (800, 270), (960, 300), (960, 330)], mix('#55736F', '#5F8A7B', tone))
    s.sky(mix('#C9B7A8', '#CFE2E0', tone), mix('#5E7F8D', '#6E9CA3', tone), 330)
    for index in range(7):
        s.rect(640 - (28 + index * 9), 344 + index * 22, 56 + index * 18, 5, mix('#F1C6A0', '#FFF6DD', tone), 2)
    for index, (x, y, width) in enumerate(((60, 300, 330), (420, 312, 380), (240, 324, 300))):
        s.rect(x + (30 + 14 * index) * t, y, width * (1 - 0.6 * t), 12, mix('#E4DCD3', '#E9F2F0', tone), 6)
    for index in range(16):
        x, long = 30 + index * 13 + index % 3 * 5, 90 + index * 37 % 70
        s.line(x, 540, x + 10, 540 - long, 4, '#3F5F52')
        s.rect(x + 6, 528 - long, 8, 26, '#8A6A45', 4)
    return s


def desk(t=1.0):
    """俯视的办公桌：便签一张张贴上去。"""
    s = Scene()
    s.sky('#D8BE9A', '#CBAE87')
    for y in range(60, 540, 96):
        s.rect(0, y, 960, 3, '#BF9F76')
    s.rect(258, 118, 400, 262, '#3B4643', 16)
    s.rect(270, 130, 376, 238, '#F5F7F4', 6)
    for index, width in enumerate((210, 300, 260, 320, 180)):
        s.rect(294, 158 + index * 36, width, 12, GREEN if index == 0 else '#C6D0CA', 6)
    s.rect(238, 380, 440, 104, '#55625D', 10)
    for row in range(3):
        for column in range(12):
            s.rect(256 + column * 34, 394 + row * 22, 28, 16, '#6F7D78', 3)
    s.circle(780, 176, 66, '#F7F2E8')
    s.circle(780, 176, 50, '#6B4A33')
    s.rect(838, 162, 38, 28, '#F7F2E8', 12)
    for index, (x, y, color) in enumerate(((716, 300, '#F4D47C'), (816, 316, '#E9A58D'), (738, 402, '#A9CBB9'))):
        if t >= (index + 1) * 0.28:
            s.rect(x, y, 88, 84, color, 3)
            s.rect(x + 14, y + 24, 56, 6, mix(color, INK, 0.45), 3)
            s.rect(x + 14, y + 42, 40, 6, mix(color, INK, 0.45), 3)
    s.line(96, 180, 190, 420, 12, GREEN)
    s.poly([(184, 422), (196, 417), (198, 440)], '#E9DCC6')
    _plant(s, 110, 110, 0.7)
    return s


def gateway(t=0.0, white=False):
    """边缘网关：指示灯依次闪烁。white 是白底产品图。"""
    s = Scene()
    s.sky('#FFFFFF' if white else '#33454C', '#EEF1F0' if white else '#22323A')
    if not white:
        for y in (70, 440):
            s.rect(0, y, 960, 20, '#4C626B')
        for index, color in enumerate(('#D9775B', '#5E9C82', '#E0B04C')):
            s.line(330 + index * 60, 366, 300 + index * 50, 540, 12, color)
    s.poly([(250, 190), (710, 190), (744, 222), (216, 222)], '#7B8B90' if white else '#61757D')
    s.rect(216, 222, 528, 150, '#4A5A60' if white else '#3D4F57', 10)
    s.rect(216, 356, 528, 16, '#36454B' if white else '#2D3C43', 8)
    for index in range(4):
        s.rect(300 + index * 60, 296, 46, 42, '#1C272B', 4)
        s.rect(308 + index * 60, 304, 30, 20, '#0F1719', 2)
    for index in range(5):
        lit = index < 2 or int(t * 40) % 5 == index
        s.circle(588 + index * 28, 262, 7, ('#6FD3A3' if index < 3 else '#F0C060') if lit else '#5B6C73')
    s.text(252, 268, 'GW-200', 26, '#DCE6E8', bold=True)
    for x in (282, 678):
        s.rect(x, 110, 12, 82, '#5B6C73', 6)
    return s


def bars(t=1.0):
    """柱状图逐根长高。"""
    s = Scene()
    s.sky('#F8F4EA', '#EFE7D8')
    for index in range(5):
        s.rect(110, 120 + index * 80, 760, 2, '#DDD2BE')
    for index, height in enumerate((96, 142, 128, 196, 236, 300)):
        grown = height * min(max(t * 2.4 - index * 0.24, 0), 1)
        s.rect(150 + index * 118, 440 - grown, 72, grown, CORAL if index == 5 else mix('#A9C4B8', GREEN, index / 6), 6)
    s.rect(110, 440, 760, 4, INK)
    return s


def corridor(t=0.0, people=1):
    """走廊：有人快步走向尽头亮着灯的会议室。"""
    s = Scene()
    s.sky('#EFE8DB', '#E3D9C6')
    s.poly([(0, 540), (390, 330), (570, 330), (960, 540)], '#BDAA8B')
    s.poly([(0, 0), (390, 130), (390, 330), (0, 540)], '#E5DCCB')
    s.poly([(960, 0), (570, 130), (570, 330), (960, 540)], '#D9CEBA')
    s.rect(390, 130, 180, 200, '#F7EFD9')
    s.rect(436, 168, 88, 162, WOOD, 3)
    s.rect(454, 188, 52, 74, '#FFF3CF', 3)
    for near, far, top, low in ((70, 180, 96, 446), (250, 320, 148, 368)):
        for side in (1, -1):
            x1, x2 = (near, far) if side == 1 else (960 - near, 960 - far)
            slope = (far - near) * 0.29
            s.poly([(x1, top), (x2, top + slope), (x2, low - slope * 1.7), (x1, low)], mix(WOOD, '#E5DCCB', 0.25 if side == 1 else 0.1))
    for index in range(people):
        s_t = min(t + index * 0.18, 1)
        size = 1.5 - 0.95 * s_t
        _person(s, 300 + 170 * s_t + index * 120 * (1 - s_t), 520 - 180 * s_t, size, (GREEN, CORAL)[index], step=t * 40 + index)
    return s


def pantry(t=0.0):
    """茶水间：杯子上的热气。"""
    s = Scene()
    s.sky('#EAF0EC', '#DCE6E0')
    for x in range(0, 960, 80):
        s.rect(x, 210, 76, 76, '#F6F9F7', 3)
        s.rect(x - 40, 290, 76, 60, '#F6F9F7', 3)
    s.rect(60, 40, 380, 130, GREEN, 6)
    s.rect(248, 40, 4, 130, '#25493F')
    s.rect(560, 90, 340, 14, WOOD, 3)
    for x, color in ((590, CORAL), (650, '#F4D47C'), (710, '#A9CBB9'), (770, '#FFFFFF')):
        s.rect(x, 48, 38, 42, color, 5)
    s.rect(0, 380, 960, 24, '#8C6A4A')
    s.rect(0, 404, 960, 136, WOOD)
    s.rect(120, 220, 170, 160, INK, 12)
    s.rect(146, 246, 118, 40, '#5B6C73', 6)
    s.circle(240, 266, 7, '#6FD3A3')
    s.rect(176, 330, 58, 50, '#F7F2E8', 6)
    s.rect(626, 336, 26, 28, '#C4654B', 10)
    s.rect(560, 322, 74, 58, CORAL, 10)
    for index in range(3):
        rise = (t * 3 + index / 3) % 1
        s.circle(582 + index * 16 + 5 * math.sin(rise * 6), 312 - 70 * rise, 8 - 5 * rise, '#C3D2CB')
    _plant(s, 830, 330, 0.8)
    return s


def street(t=0.0):
    """下班后的街角，窗户一扇扇暗下来。"""
    s = Scene()
    s.sky('#1F2F45', '#5A5F7A')
    s.circle(790, 96, 34, '#F4E7C4')
    for index, (x, width, height) in enumerate(((0, 170, 300), (180, 130, 380), (320, 190, 260), (520, 150, 410), (680, 280, 320))):
        s.rect(x, 440 - height, width, height, ('#2B3B50', '#34475E', '#2F4157')[index % 3])
        for row in range(height // 56):
            for column in range(width // 42):
                order = (index * 7 + row * 5 + column * 11) % 20 / 20
                s.rect(x + 14 + column * 42, 462 - height + row * 54, 20, 26, '#F3CE7E' if order > 0.35 + 0.6 * t else '#40536A', 2)
    s.rect(0, 440, 960, 100, '#4A5668')
    s.rect(0, 440, 960, 8, '#66748A')
    s.rect(330, 462, 242, 40, '#7A7F84', 20)
    s.rect(446, 190, 10, 280, '#151D26')
    s.rect(420, 178, 62, 16, '#151D26', 6)
    s.circle(451, 202, 13, '#FFE9A8')
    _person(s, 250 + 330 * t, 506, 0.95, CORAL, step=t * 30)
    return s


def portrait(clothes, hair, style, back='#E6EDE8'):
    """人物半身像：简单的色块，没有五官。style：short 短发，bob 齐肩，bun 盘发，grey 眼镜。"""
    s = Scene(600, 600)
    s.sky(back, mix(back, '#FFFFFF', 0.4))
    skin = '#EBC6A4'
    if style == 'bob':
        s.rect(196, 150, 208, 230, hair, 90)
    if style == 'bun':
        s.circle(300, 130, 46, hair)
    s.rect(264, 330, 72, 110, mix(skin, '#A5744E', 0.25), 24)
    s.rect(130, 412, 340, 260, clothes, 96)
    s.poly([(262, 412), (338, 412), (300, 490)], '#FFFFFF')
    s.rect(222, 176, 156, 200, skin, 76)
    s.rect(214, 156, 172, 76, hair, 38)
    s.rect(214, 190, 26, 78, hair, 12)
    s.rect(360, 190, 26, 78, hair, 12)
    if style == 'grey':
        for x in (238, 306):
            s.rect(x, 252, 58, 42, INK, 14)
            s.rect(x + 5, 257, 48, 32, mix(skin, '#FFFFFF', 0.5), 10)
        s.rect(294, 268, 14, 5, INK)
    return s


def poster(title, lines, foot):
    """竖版海报：墨绿底，一条上升的折线。"""
    s = Scene(720, 1280)
    s.sky('#234A40', '#17332C')
    points = [(0, 930), (120, 880), (240, 900), (360, 770), (480, 800), (600, 640), (720, 560)]
    s.poly(points + [(720, 1280), (0, 1280)], '#2C5A4E')
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        s.line(x1, y1, x2, y2, 10, '#E9DCC6')
    for x, y in points[1:-1]:
        s.circle(x, y, 13, CORAL)
    for index, line in enumerate(title):
        s.text(64, 210 + index * 92, line, 76, CREAM, bold=True)
    for index, line in enumerate(lines):
        s.text(66, 250 + len(title) * 92 + index * 46, line, 28, '#B9CEC4')
    s.text(66, 1200, foot, 26, '#B9CEC4')
    return s


def cover(kind, back, front):
    """方形封面：几种几何图案。"""
    s = Scene(600, 600)
    s.sky(back, mix(back, '#000000', 0.18))
    if kind == 'rings':
        for index in range(6):
            s.circle(300, 330, 250 - index * 42, mix(front, back, index % 2 * 0.72 + index * 0.03))
    elif kind == 'waves':
        for index in range(6):
            top = 190 + index * 66
            wave_line = [(x, top + 26 * math.sin(x / 70 + index * 0.9)) for x in range(0, 621, 20)]
            s.poly(wave_line + [(620, 600), (0, 600)], mix(front, back, index / 6))
    elif kind == 'steps':
        for index in range(7):
            s.rect(60 + index * 70, 470 - index * 52, 54, 70 + index * 52, mix(back, front, 0.3 + index * 0.1), 8)
    elif kind == 'sun':
        s.circle(300, 300, 150, front)
        for index in range(5):
            s.rect(90, 330 + index * 40, 420, 14 + index * 4, mix(back, '#000000', 0.05))
    else:
        for index in range(25):
            s.circle(100 + index % 5 * 100, 100 + index // 5 * 100, 14 + index * 7 % 26, mix(front, back, index * 3 % 7 / 9))
    return s


# ==================== 幻灯片与票据 ====================

def _wrap(value, count):
    """按宽度折行：汉字算 1，字母数字算 0.55。"""
    lines, line, width = [], '', 0
    for char in value:
        size = 0.55 if ord(char) < 0x2E80 else 1
        if width + size > count and char not in '，。、；：）》”':
            lines.append(line)
            line, width = '', 0
        line, width = line + char, width + size
    return lines + [line]


def slide(number, title, points, dark=False, note=''):
    """一页幻灯片。dark 是封面样式；note 是左侧的小标题。"""
    s = Scene(1280, 720)
    if dark:
        s.sky('#234A40', '#1B3A32')
        s.circle(1120, 150, 260, '#2C5A4E')
        s.circle(1120, 150, 170, '#3A6E60')
        s.rect(96, 236, 72, 8, CORAL)
        for index, line in enumerate(_wrap(title, 13)):
            s.text(96, 330 + index * 84, line, 66, CREAM, bold=True)
        for index, line in enumerate(points):
            s.text(98, 540 + index * 44, line, 28, '#B9CEC4')
        return s
    s.sky('#FBF8F1', '#F4EEE2')
    s.rect(0, 0, 18, 720, GREEN)
    s.text(84, 92, note, 22, CORAL, bold=True)
    s.text(84, 156, title, 46, INK, bold=True)
    top = 236
    for index, point in enumerate(points):
        lines = _wrap(point, 34)
        s.circle(106, top + 10, 20, GREEN)
        s.text(106, top + 18, str(index + 1), 22, CREAM, 'middle', True)
        for offset, line in enumerate(lines):
            s.text(152, top + 20 + offset * 40, line, 28, INK)
        top += 54 + len(lines) * 40
    s.text(1200, 672, str(number), 22, '#9AA5A0', 'end')
    return s


def paper(lines, title=None, back='#C9BDA8', plate=False):
    """一张票据或铭牌的照片。lines 是 (左, 右) 两列；plate 是金属铭牌。"""
    s = Scene(900, 200 + 58 * len(lines))
    s.sky(back, mix(back, '#000000', 0.12))
    ink, face = ('#E4EAEC', '#46555B') if plate else (INK, '#FFFDF7')
    s.rect(70, 56, 760, s.height - 104, mix(back, '#000000', 0.25), 12)
    s.rect(62, 46, 760, s.height - 104, face, 12)
    top = 112
    if title:
        s.text(442, top, title, 34, ink, 'middle', True)
        s.rect(100, top + 22, 684, 2, mix(face, ink, 0.4))
        top += 66
    for left, right in lines:
        s.text(104, top, left, 26, ink)
        s.text(780, top, right, 26, ink, 'end')
        top += 52
    return s
