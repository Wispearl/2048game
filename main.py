import random
import os
from kivy.lang import Builder
from kivy.app import App
from kivy.animation import Animation
from kivy.graphics import BorderImage, Color
from kivy.properties import ListProperty, NumericProperty
from kivy.uix.widget import Widget
from kivy.vector import Vector
from kivy.core.window import Window, Keyboard
from kivy.utils import get_color_from_hex

# -------------------------- 1. 先获取资源路径（解决打包后资源缺失） --------------------------
# 获取当前脚本的运行路径（兼容开发/打包环境）
current_path = os.path.dirname(os.path.abspath(__file__))
# 拼接资源文件路径（cell.png 和 board.jpg）
cell_image_path = os.path.join(current_path, 'cell.png')
board_image_path = os.path.join(current_path, 'board.jpg')

# -------------------------- 2. 先定义所有类（确保KV加载时能识别） --------------------------
spacing = 15

colors = ('eee4da','ede0c8','f2b179','f59563','f67c5f','f65e3b','edcf72','edcc61','edc850','edc53f','edc22e')

title_colors = {2 ** i: color for i, color in enumerate(colors, start=1)}

key_vectors = {
    Keyboard.keycodes['up']: (0,1),
    Keyboard.keycodes['down']: (0,-1),
    Keyboard.keycodes['left']: (-1,0),
    Keyboard.keycodes['right']: (1,0),
}

class Tile(Widget):             # 方块类
    font_size = NumericProperty(24)
    number = NumericProperty(2)
    color = ListProperty(get_color_from_hex(title_colors[2]))
    number_color = ListProperty(get_color_from_hex('776e65'))

    def __init__(self, number=2,**kwargs):
        super(Tile, self).__init__(**kwargs)
        self.font_size = 0.5 * self.width
        self.number = number
        self.update_colors()

    def update_colors(self):                    # 更新颜色
        self.color = get_color_from_hex(title_colors[self.number])
        if self.number > 4:
            self.number_color = get_color_from_hex('f9f6f2')

    def resize(self, pos, size):          # 计算大小和位置
        self.pos = pos
        self.size = size
        self.font_size = 0.5 * self.width

def all_cells(flip_x=False, flip_y=False):              # 遍历所有网格
    for x in (reversed(range(4)) if flip_x else range(4)):
        for y in (reversed(range(4)) if flip_y else range(4)):
            yield (x, y)

class Board(Widget):            # 棋盘类
    b = None
    moving = False

    def __init__(self,**kwargs):
        super(Board, self).__init__(**kwargs)
        self.resize()

    def reset(self):        # 重置
        self.b = [[None for i in range(4)] for j in range(4)]
        self.new_tile()
        self.new_tile()

    def new_tile(self,*args):               # 新增方块
        empty_cells = [(x,y) for x,y in all_cells() if self.b[x][y] is None]
        if not empty_cells:
            print('Game over (tentative: no cells)')
            return

        x,y = random.choice(empty_cells)
        tile = Tile(pos=self.cell_pos(x,y), size=self.cell_size)
        self.b[x][y] = tile
        self.add_widget(tile)

        if len(empty_cells) == 1 and self.is_deadlocked():
            print('Game over (board is deadlocked)')

        self.moving = False

    def is_deadlocked(self):
        for x,y in all_cells():
            if self.b[x][y] is None:
                return False

            number = self.b[x][y].number
            # 修复换行格式，去除多余反斜杠
            if self.can_combine(x + 1, y, number) or self.can_combine(x, y + 1, number):
                return False
        # 修复缩进：return True 不在if语句内，确保遍历完所有单元格再返回
        return True

    def move(self, dir_x,dir_y):            # 移动
        if self.moving:
            return
        dir_x = int(dir_x)
        dir_y = int(dir_y)

        for board_x,board_y in all_cells(dir_x>0, dir_y>0):
            tile = self.b[board_x][board_y]
            if not tile:
                continue

            x,y = board_x,board_y
            while self.can_move(x+dir_x, y+dir_y):
                self.b[x][y] = None
                x += dir_x
                y += dir_y
                self.b[x][y] = tile

            if self.can_combine(x + dir_x, y + dir_y, tile.number):
                self.b[x][y] = None
                x += dir_x
                y += dir_y
                self.remove_widget(self.b[x][y])
                self.b[x][y] = tile
                tile.number *= 2
                if tile.number == 2048:
                    print('You win the game')
                tile.update_colors()

            if x == board_x and y == board_y:
                continue
            anim = Animation(pos = self.cell_pos(x,y), duration = 0.25, transition='linear')
            if not self.moving:
                anim.on_complete = self.new_tile
                self.moving = True

            anim.start(tile)

    def cell_pos(self, board_x, board_y):         # 方块位置
        return (self.x + board_x * (self.cell_size[0] + spacing) + spacing,
                self.y + board_y * (self.cell_size[1] + spacing) + spacing)

    def valid_cell(self, board_x, board_y):       # 判断是否可以移动
        return (board_x >=0 and board_y >=0 and board_x <=3 and board_y <=3)

    def can_move(self, board_x, board_y):         # 移动判断
        return (self.valid_cell(board_x, board_y) and self.b[board_x][board_y] is None)

    def can_combine(self, board_x, board_y, number):       # 判断合并
        return (self.valid_cell(board_x, board_y) and self.b[board_x][board_y] is not None and self.b[board_x][board_y].number == number)

    def resize(self,*args):                     # 初始化尺寸
        self.cell_size = (0.25*(self.width - 5 * spacing),)*2

        # redraw background
        self.canvas.before.clear()
        with self.canvas.before:
            # 应用拼接后的board.jpg路径
            BorderImage(pos = self.pos, size = self.size, source = board_image_path)
            Color(*get_color_from_hex('ccc0b4'))
            for board_x,board_y in all_cells():
                # 应用拼接后的cell.png路径
                BorderImage(pos = self.cell_pos(board_x,board_y), size = self.cell_size, source = cell_image_path)

        if not self.b:
            return

        for board_x,board_y in all_cells():
            tile = self.b[board_x][board_y]
            if tile:
                tile.resize(pos = self.cell_pos(board_x,board_y), size = self.cell_size)

    def on_key_down(self, window, key,*args):     # 回调函数
        if key in key_vectors:
            self.move(*key_vectors[key])

    def on_touch_up(self, touch):       # 回调函数
        v = Vector(touch.pos) - Vector(touch.opos)
        if v.length() < 20:
            return

        if abs(v.x) > abs(v.y):
            v.y = 0
        else:
            v.x = 0

        self.move(*v.normalize())

    on_pos = resize
    on_size = resize

# -------------------------- 3. 后加载KV文件（确保类已定义） --------------------------
# 显式加载game.kv（此时Tile、Board类已定义，可正常识别）
Builder.load_file('game.kv')

class GameApp(App):
    def build(self):
        # 修复：延迟获取board实例，确保KV根控件初始化完成
        # 方法1：使用Clock.schedule_once延迟执行reset
        from kivy.clock import Clock
        Clock.schedule_once(self.init_board, 0.1)
        return self.root  # 显式返回根控件

    def init_board(self, dt):
        # 此时self.root已完全初始化，可安全访问ids
        board = self.root.ids.board
        board.reset()
        Window.bind(on_key_down=board.on_key_down)

if __name__ == '__main__':
    Window.clearcolor = get_color_from_hex('faf8ef')
    GameApp().run()