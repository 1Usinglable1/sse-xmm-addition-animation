from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Sequence

from manim import (
    Arrow, Create, DashedLine, DOWN, FadeIn, FadeOut,
    LEFT, Line, Rectangle, RIGHT, Scene, SurroundingRectangle, Text, UP, VGroup, config,
)

config.background_color = "#030405"
config.pixel_width = 1920
config.pixel_height = 1080
config.frame_rate = 30

TEXT, MUTED, GRID = "#E7E9ED", "#9AA4B1", "#52606F"
BLUE, CYAN, GREEN = "#64A9FF", "#53D6E4", "#73E69B"
GOLD, PANEL = "#F6C945", "#0A0D11"
FONT, MONO = "Segoe UI", "Consolas"


@dataclass(frozen=True)
class SlideData:
    title: str
    subtitle: str
    command: str
    lane_bits: int
    lhs: Sequence[str]
    rhs: Sequence[str]
    result: Sequence[str]
    lhs_code: Sequence[str]
    rhs_code: Sequence[str]
    result_code: Sequence[str]
    footer: str

    @property
    def lane_count(self) -> int:
        return len(self.lhs)


INT128_ASM = (
    "MOVQ   rax, xmm0",
    "MOVQ   rbx, xmm1",
    "PEXTRQ rdx, xmm0, 1",
    "PEXTRQ rcx, xmm1, 1",
    "ADD    rax, rbx",
    "ADC    rdx, rcx",
    "MOVQ   xmm0, rax",
    "PINSRQ xmm0, rdx, 1",
)


SIMD_SLIDES = (
    SlideData(
        "2 × int64 + 2 × int64",
        "два упакованных целых • независимые 64-битные дорожки",
        "PADDQ xmm0, xmm1", 64,
        ("20", "100"), ("7", "50"), ("27", "150"),
        ("0x0000000000000014", "0x0000000000000064"),
        ("0x0000000000000007", "0x0000000000000032"),
        ("0x000000000000001B", "0x0000000000000096"),
        "Одна инструкция PADDQ складывает две пары 64-битных целых.",
    ),
    SlideData(
        "4 × int32 + 4 × int32",
        "четыре упакованных целых • независимые 32-битные дорожки",
        "PADDD xmm0, xmm1", 32,
        ("8", "12", "20", "30"), ("4", "3", "2", "1"),
        ("12", "15", "22", "31"),
        ("0x00000008", "0x0000000C", "0x00000014", "0x0000001E"),
        ("0x00000004", "0x00000003", "0x00000002", "0x00000001"),
        ("0x0000000C", "0x0000000F", "0x00000016", "0x0000001F"),
        "Одна инструкция PADDD складывает четыре пары 32-битных целых.",
    ),
    SlideData(
        "2 × double + 2 × double",
        "два упакованных числа IEEE 754 binary64 в каждом XMM",
        "ADDPD xmm0, xmm1", 64,
        ("1.50", "−2.25"), ("2.00", "0.75"), ("3.50", "−1.50"),
        ("0x3FF8000000000000", "0xC002000000000000"),
        ("0x4000000000000000", "0x3FE8000000000000"),
        ("0x400C000000000000", "0xBFF8000000000000"),
        "Одна инструкция ADDPD складывает две пары чисел двойной точности.",
    ),
    SlideData(
        "4 × float32 + 4 × float32",
        "четыре упакованных числа IEEE 754 binary32 в каждом XMM",
        "ADDPS xmm0, xmm1", 32,
        ("1.0", "2.5", "−3.0", "4.0"),
        ("0.5", "1.5", "2.0", "−1.0"),
        ("1.5", "4.0", "−1.0", "3.0"),
        ("0x3F800000", "0x40200000", "0xC0400000", "0x40800000"),
        ("0x3F000000", "0x3FC00000", "0x40000000", "0xBF800000"),
        ("0x3FC00000", "0x40800000", "0xBF800000", "0x40400000"),
        "Одна инструкция ADDPS складывает четыре пары чисел одинарной точности.",
    ),
)


SCALAR_SLIDES = (
    SlideData(
        "int128 + int128",
        "одно 128-битное целое в каждом XMM • x86-64 с SSE4.1",
        "\n".join(INT128_ASM), 128,
        ("2^64 − 1",), ("1",), ("2^64",),
        ("0x0000000000000000FFFFFFFFFFFFFFFF",),
        ("0x00000000000000000000000000000001",),
        ("0x00000000000000010000000000000000",),
        "ADD передаёт перенос из младших разрядов в ADC.",
    ),
    SlideData(
        "float128 + float128",
        "одно число IEEE 754 binary128 в каждом XMM",
        "CALL __addtf3", 128,
        ("1.25",), ("2.50",), ("3.75",),
        ("0x3FFF4000000000000000000000000000",),
        ("0x40004000000000000000000000000000",),
        ("0x4000E000000000000000000000000000",),
        "Программное сложение через libgcc • соглашение о вызовах System V AMD64",
    ),
)


def text(
    value: str, size: int, color: str = TEXT, *, bold=False, mono=False, colors=None,
) -> Text:
    return Text(
        value, font=MONO if mono else FONT, font_size=size, color=color,
        weight="BOLD" if bold else "NORMAL", line_spacing=0.82,
        disable_ligatures=mono, t2c=colors or {},
    )


def value_label(value: str, size: int, color: str, *, bold=False, mono=False) -> VGroup | Text:
    """Render powers such as 2^64 with a compact raised exponent, without LaTeX."""
    match = re.fullmatch(r"2\^(\d+)(.*)", value)
    if not match:
        return text(value, size, color, bold=bold, mono=mono)
    base = text("2", size, color, bold=bold, mono=mono)
    exponent = text(match.group(1), max(9, round(size * 0.52)), color, bold=bold, mono=mono)
    exponent.next_to(base, UP + RIGHT, buff=0.01).shift(DOWN * 0.05)
    parts = VGroup(base, exponent)
    tail_value = match.group(2).strip()
    if tail_value:
        tail = text(f" {tail_value}", size, color, bold=bold, mono=mono)
        tail.next_to(exponent, RIGHT, buff=0.04).align_to(base, DOWN)
        parts.add(tail)
    return parts


def bit_range(index: int, bits: int) -> str:
    high = 127 - index * bits
    return f"[{high}:{high - bits + 1}]"


def lane_word(count: int) -> str:
    return "дорожка" if count == 1 else "дорожки" if count in (2, 3, 4) else "дорожек"


class RegisterRow(VGroup):
    WIDTH, HEIGHT, CENTER_X = 8.30, 1.02, -1.12

    def __init__(
        self, name: str, values: Sequence[str], codes: Sequence[str], bits: int,
        color: str,
    ) -> None:
        super().__init__()
        count = len(values)
        self.outer = Rectangle(
            width=self.WIDTH, height=self.HEIGHT, stroke_color=color,
            stroke_width=1.5, fill_color=PANEL, fill_opacity=1,
        )
        self.name = text(name, 19, color, bold=True, mono=True)
        if self.name.width > 1.45:
            self.name.scale_to_fit_width(1.45)
        self.name.next_to(self.outer, LEFT, buff=0.22)
        lane_width = self.WIDTH / count
        self.separators, self.contents = VGroup(), VGroup()

        for index, (value, code) in enumerate(zip(values, codes)):
            lane_x = -self.WIDTH / 2 + lane_width * (index + 0.5)
            value_text = value_label(
                value, 23 if count < 4 else 21, color,
                bold=True, mono=True,
            )
            code_text = text(code, 12 if count < 4 else 10, MUTED, mono=True)
            range_text = text(bit_range(index, bits), 10, MUTED, mono=True)
            for item in (value_text, code_text, range_text):
                if item.width > lane_width - 0.16:
                    item.scale_to_fit_width(lane_width - 0.16)
            value_text.move_to([lane_x, 0.25, 0])
            code_text.move_to([lane_x, -0.04, 0])
            range_text.move_to([lane_x, -0.34, 0])
            self.contents.add(VGroup(value_text, code_text, range_text))
            if index:
                x = -self.WIDTH / 2 + lane_width * index
                self.separators.add(DashedLine(
                    [x, -self.HEIGHT / 2, 0], [x, self.HEIGHT / 2, 0],
                    color=GRID, dash_length=0.06, dashed_ratio=0.55, stroke_width=1.2,
                ))

        self.add(self.outer, self.separators, self.contents, self.name)
        self.shift([self.CENTER_X, 0, 0])

    def hex_half(self, *, high: bool) -> VGroup:
        # Skip the 0x prefix. The complete scalar remains one uninterrupted label.
        digits = self.contents[0][1]
        return digits[2:18] if high else digits[18:34]


def lane_centers(register: RegisterRow, count: int) -> list[float]:
    left, width = register.outer.get_left()[0], register.outer.width
    return [left + width / count * (i + 0.5) for i in range(count)]


def lane_marker(register: RegisterRow, slide: SlideData) -> VGroup:
    left, right = register.outer.get_left()[0], register.outer.get_right()[0]
    y = register.outer.get_top()[1] + 0.16
    count = slide.lane_count
    width = register.outer.width / count
    line = Line([left, y, 0], [right, y, 0], color=GOLD, stroke_width=1.2)
    ticks = VGroup(*(
        Line([left + width * i, y, 0], [left + width * i, y - 0.12, 0], color=GOLD, stroke_width=1.2)
        for i in range(count + 1)
    ))
    if count == 1:
        scalar = text("128 бит • одно число", 14, TEXT, bold=True, mono=True)
        return VGroup(line, ticks, scalar.next_to(line, UP, buff=0.11))
    labels = VGroup(*(
        text(f"{slide.lane_bits} бит", 12, TEXT, mono=True).move_to([left + width * (i + 0.5), y + 0.12, 0])
        for i in range(count)
    ))
    summary = text(
        f"128 бит = {count} {lane_word(count)} × {slide.lane_bits} бит",
        14, TEXT, bold=True, mono=True,
    ).next_to(line, UP, buff=0.22)
    return VGroup(line, ticks, labels, summary)


def command_panel(slide: SlideData) -> tuple[VGroup, VGroup, Text]:
    frame = Rectangle(
        width=3.30, height=4.89, stroke_color=GRID, stroke_width=1.2,
        fill_color="#07090C", fill_opacity=1,
    ).move_to([5.05, -0.06, 0])
    heading = text("ИСПОЛНЯЕМЫЙ КОД", 15, MUTED, bold=True, mono=True)
    heading.move_to([5.05, 1.93, 0])
    # Показываем направление записи явно: вычисленное значение становится xmm0.
    result = text("РЕЗУЛЬТАТ → XMM0", 17, GREEN, bold=True, mono=True)
    result.move_to([5.05, -1.98, 0])

    lines = VGroup()
    instructions = slide.command.splitlines()
    for index, instruction in enumerate(instructions):
        opcode = instruction.split()[0]
        colors = {opcode: GOLD, "xmm0": BLUE, "xmm1": CYAN}
        if opcode == "CALL":
            colors["__addtf3"] = GOLD
        if len(instructions) > 1:
            colors.update(rax=BLUE, rdx=BLUE, rbx=CYAN, rcx=CYAN)
            if index >= 6:
                colors.update(xmm0=GREEN, rax=GREEN, rdx=GREEN)
        lines.add(text(instruction, 16 if len(instructions) > 1 else 19, bold=True, mono=True, colors=colors))
    lines.arrange(DOWN, buff=0.17, aligned_edge=LEFT)
    if lines.width > 2.82:
        lines.scale_to_fit_width(2.82)
    lines.move_to([5.05, -0.02, 0])
    rule = Line([3.68, -1.64, 0], [6.42, -1.64, 0], color=GRID, stroke_width=1.0)
    return VGroup(frame, heading, lines, rule), lines, result


def operation_pipeline(slide: SlideData, rhs: RegisterRow, result: RegisterRow) -> tuple[VGroup, VGroup]:
    label = slide.command if slide.lane_count == 1 else slide.command.split()[0]
    center_x = RegisterRow.CENTER_X
    width = 2.30 if slide.lane_count == 1 else 1.52
    block_height = 0.50 if slide.lane_count > 1 else 0.38
    block = Rectangle(
        width=width, height=block_height, stroke_color=GOLD, stroke_width=1.4,
        fill_color="#171305", fill_opacity=1,
    ).move_to([center_x, -1.12, 0])
    caption = text(label, 14, GOLD, bold=True, mono=True)
    if slide.lane_count > 1:
        single = text("ОДНА ИНСТРУКЦИЯ", 8, MUTED, bold=True, mono=True)
        block_content = VGroup(single, caption).arrange(DOWN, buff=0.02).move_to(block)
    else:
        block_content = VGroup(caption.move_to(block))
    incoming, outgoing = VGroup(), VGroup()
    for lane_x in lane_centers(rhs, slide.lane_count):
        port_x = center_x + (lane_x - center_x) * 0.18
        incoming.add(Arrow(
            [lane_x, rhs.outer.get_bottom()[1] - 0.04, 0],
            [port_x, block.get_top()[1] + 0.03, 0],
            buff=0, color=GOLD, stroke_width=2, tip_length=0.15,
            max_tip_length_to_length_ratio=0.24,
        ))
        outgoing.add(Arrow(
            [port_x, block.get_bottom()[1] - 0.03, 0],
            [lane_x, result.outer.get_top()[1] + 0.04, 0],
            buff=0, color=GREEN, stroke_width=2, tip_length=0.15,
            max_tip_length_to_length_ratio=0.24,
        ))
    return VGroup(incoming, block, block_content), outgoing


def arithmetic_step(title: str, values: str, colors: dict[str, str]) -> VGroup:
    box = Rectangle(
        width=7.55, height=1.10, stroke_color=GOLD, stroke_width=1.2,
        fill_color="#13110A", fill_opacity=1,
    ).move_to([RegisterRow.CENTER_X, -1.12, 0])
    header = text(title, 14, GOLD, bold=True, mono=True)
    detail = text(values, 17, TEXT, bold=True, mono=True, colors=colors)
    if detail.width > 7.12:
        detail.scale_to_fit_width(7.12)
    content = VGroup(header, detail).arrange(DOWN, buff=0.14).move_to(box)
    return VGroup(box, content)


class SSEAdditionAnimation(Scene):
    def construct(self) -> None:
        for slide in SIMD_SLIDES:
            self.show_slide(slide)
        section_heading = self.show_scalar_divider()
        for slide in SCALAR_SLIDES:
            self.show_slide(slide, section_heading=section_heading)
        self.play(FadeOut(section_heading), run_time=0.35)

    def show_scalar_divider(self) -> Text:
        heading = text("Не являются SIMD-инструкциями", 38, GOLD, bold=True, mono=True)
        heading.move_to([0, 0, 0])
        self.play(FadeIn(heading), run_time=0.50)
        self.wait(1.30)
        self.play(heading.animate.scale(0.55).move_to([0, 3.64, 0]), run_time=0.95)
        return heading

    def show_slide(self, slide: SlideData, *, section_heading: Text | None = None) -> None:
        title_y = 3.06 if section_heading is not None else 3.48
        title_position = [RegisterRow.CENTER_X, title_y, 0]
        title = text(slide.title, 32, TEXT, bold=True, mono=True).move_to(title_position)
        subtitle = text(slide.subtitle, 16, MUTED, mono=True).next_to(title, DOWN, buff=0.10)
        if subtitle.width > 10.1:
            subtitle.scale_to_fit_width(10.1)
        mode = text("XMM / 128 БИТ", 14, GREEN, bold=True, mono=True).move_to([5.05, title_y - 0.01, 0])
        mode_line = Line(
            [3.40, title_y - 0.30, 0], [6.70, title_y - 0.30, 0], color=GREEN, stroke_width=1.0,
        )

        lhs = RegisterRow("xmm0 (A)", slide.lhs, slide.lhs_code, slide.lane_bits, BLUE).shift(UP * 1.43)
        rhs = RegisterRow("xmm1 (B)", slide.rhs, slide.rhs_code, slide.lane_bits, CYAN).shift(UP * 0.08)
        result = RegisterRow(
            "РЕЗУЛЬТАТ", slide.result, slide.result_code, slide.lane_bits, GREEN,
        ).shift(DOWN * 2.35)
        marker = lane_marker(lhs, slide)
        pluses = VGroup(*(
            text("+", 22, GOLD, bold=True, mono=True).move_to([x, 0.75, 0])
            for x in lane_centers(lhs, slide.lane_count)
        ))
        panel, code_lines, destination = command_panel(slide)
        footer = text(slide.footer, 16, TEXT, bold=True)
        if footer.width > 11.7:
            footer.scale_to_fit_width(11.7)
        footer.move_to([0, -3.45, 0])

        registers = VGroup(lhs, rhs, marker, pluses)
        if section_heading is None:
            self.play(FadeIn(VGroup(title, subtitle, mode, mode_line)), run_time=0.45)
            self.play(FadeIn(registers), FadeIn(panel), run_time=0.65)
        else:
            title.move_to([0, 0, 0])
            self.play(FadeIn(title), run_time=0.45)
            self.wait(0.70)
            self.play(title.animate.move_to(title_position), FadeIn(VGroup(mode, mode_line)), run_time=0.65)
            self.play(FadeIn(registers), FadeIn(panel), FadeIn(subtitle), run_time=0.65)
        if len(code_lines) > 1:
            self.animate_int128(slide, lhs, rhs, result, code_lines, destination)
        else:
            pipeline, outgoing = operation_pipeline(slide, rhs, result)
            cursor = SurroundingRectangle(code_lines, buff=0.10, color=GOLD, stroke_width=1.5)
            self.play(FadeIn(pipeline), Create(cursor), run_time=0.55)
            self.play(FadeIn(result), FadeIn(outgoing), FadeIn(destination), run_time=0.55)
        self.play(FadeIn(footer), run_time=0.35)
        self.wait(5)
        self.play(*(FadeOut(item) for item in self.mobjects if item is not section_heading), run_time=0.35)

    def animate_int128(self, slide, lhs, rhs, result, code_lines, destination) -> None:
        a = int(slide.lhs_code[0], 16)
        b = int(slide.rhs_code[0], 16)
        mask = (1 << 64) - 1
        a_low, b_low = a & mask, b & mask
        a_high, b_high = a >> 64, b >> 64
        low_total = a_low + b_low
        low, carry = low_total & mask, low_total >> 64
        high = (a_high + b_high + carry) & mask
        input_colors = {"RAX": BLUE, "RDX": BLUE, "RBX": CYAN, "RCX": CYAN, "CF": GOLD}
        output_colors = {"xmm0": GREEN, "RAX": GREEN, "RDX": GREEN}
        steps = (
            (0, 2, "MOVQ — извлечение младших 64 бит",
             f"RAX ← {a_low:#018X}     RBX ← {b_low:#X}", input_colors, 2.0),
            (2, 4, "PEXTRQ — извлечение старших 64 бит",
             f"RDX ← {a_high:#X}     RCX ← {b_high:#X}", input_colors, 1.9),
            (4, 5, "ADD — сложение младших 64 бит",
             f"RAX ← {a_low:#X} + {b_low:#X} → {low:#X}     CF = {carry}", input_colors, 2.6),
            (5, 6, "ADC — сложение старших 64 бит с переносом",
             f"RDX ← {a_high:#X} + {b_high:#X} + {carry} → {high:#X}     CF на входе = {carry}", input_colors, 2.6),
            (6, 7, "MOVQ — запись младших 64 бит результата",
             f"xmm0[63:0] ← RAX = {low:#X}", output_colors, 1.6),
            (7, 8, "PINSRQ — запись старших 64 бит результата",
             f"xmm0[127:64] ← RDX = {high:#X}", output_colors, 0.7),
        )
        card = cursor = None
        for start, stop, title, detail, colors, hold in steps:
            if start == 2:
                lhs.hex_half(high=False).set_color(MUTED)
                rhs.hex_half(high=False).set_color(MUTED)
            if start == 4:
                lhs.hex_half(high=True).set_color(MUTED)
                rhs.hex_half(high=True).set_color(MUTED)
            if start in (0, 2):
                lhs.hex_half(high=start == 2).set_color(BLUE)
                rhs.hex_half(high=start == 2).set_color(CYAN)

            next_card = arithmetic_step(title, detail.replace("0X", "0x"), colors)
            focus = VGroup(*code_lines[start:stop])
            next_cursor = SurroundingRectangle(
                focus, buff=0.09, color=GOLD, stroke_width=1.5,
            )
            transition = [FadeIn(next_card), FadeIn(next_cursor)]
            if card is not None:
                transition += [FadeOut(card), FadeOut(cursor)]
            if stop == len(code_lines):
                transition += [FadeIn(result), FadeIn(destination)]
            self.play(*transition, run_time=0.28)
            card, cursor = next_card, next_cursor
            self.wait(hold)


class Int128Addition(SSEAdditionAnimation):
    def construct(self) -> None:
        self.show_slide(SCALAR_SLIDES[0])


class Int64Addition(SSEAdditionAnimation):
    def construct(self) -> None:
        self.show_slide(SIMD_SLIDES[0])


class Int32Addition(SSEAdditionAnimation):
    def construct(self) -> None:
        self.show_slide(SIMD_SLIDES[1])


class Float128Addition(SSEAdditionAnimation):
    def construct(self) -> None:
        self.show_slide(SCALAR_SLIDES[1])


class DoubleAddition(SSEAdditionAnimation):
    def construct(self) -> None:
        self.show_slide(SIMD_SLIDES[2])


class Float32Addition(SSEAdditionAnimation):
    def construct(self) -> None:
        self.show_slide(SIMD_SLIDES[3])

