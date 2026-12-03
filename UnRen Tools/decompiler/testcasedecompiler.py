# Copyright (c) 2016-2024 Jackmcbarn, CensoredUsername
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from .util import DecompilerBase, split_logical_lines, Dispatcher, string_escape
from renpy.test import testast

# Main API

def pprint(out_file, ast, options,
           indent_level=0, linenumber=1, skip_indent_until_write=False):
    return TestcaseDecompiler(out_file, options).dump(
        ast, indent_level, linenumber, skip_indent_until_write)

# Implementation

class TestcaseDecompiler(DecompilerBase):
    """
    An object which handles the decompilation of renpy testcase statements
    """

    # This dictionary is a mapping of Class: unbound_method, which is used to determine
    # what method to call for which testast class
    dispatch = Dispatcher()

    def print_node(self, ast):
        if hasattr(ast, 'linenumber'):
            self.advance_to_line(ast.linenumber)
        self.dispatch.get(type(ast), type(self).print_unknown)(self, ast)

    def print_selector(self, ast):
        name = type(ast).__name__
        if name == "TextSelector":
            self.write(f'"{string_escape(ast.pattern)}"')
            if getattr(ast, 'raw', False):
                self.write(" raw")
            if getattr(ast, 'expression', False):
                self.write(" expression")
        elif name == "DisplayableSelector":
            parts = []
            if getattr(ast, 'screen', None) is not None:
                parts.append(f'screen {ast.screen}')
            if getattr(ast, 'id', None) is not None:
                parts.append(f'id {ast.id}')
            if getattr(ast, 'layer', None) is not None:
                parts.append(f'layer {ast.layer}')
            if parts:
                self.write(" ".join(parts))
            else:
                self.write("click")
        else:
            self.write("click")
        if getattr(ast, 'wait_for_focus', False):
            self.write(" focused")

    def print_selector_driven(self, ast):
        position = getattr(ast, 'position', None)
        selector = getattr(ast, 'selector', None)
        if position is not None:
            self.write(f'pos {position}')
        elif selector is not None:
            self.print_selector(selector)
        else:
            self.write("pos (0, 0)")

    @dispatch(testast.Python)
    def print_python(self, ast):
        self.indent()
        code = ast.source
        if code[0] == '\n':
            self.write("python:")
            with self.increase_indent():
                self.write_lines(split_logical_lines(code[1:]))
        else:
            self.write(f'$ {code}')

    @dispatch(testast.If)
    def print_if(self, ast):
        entries = ast.entries
        for i, (condition, block) in enumerate(entries):
            self.indent()
            keyword = "if" if i == 0 else "elif"
            if isinstance(condition, str):
                self.write(f'{keyword} {condition}:')
            elif type(condition).__name__ == "Eval" and getattr(condition, 'expr', None) == "True" and i == len(entries) - 1:
                self.write("else:")
            else:
                self.write(f'{keyword} ')
                self.skip_indent_until_write = True
                self.print_node(condition)
                self.write(":")
            if hasattr(block, 'block'):
                block = block.block
            self.print_nodes(block, extra_indent=1)

    @dispatch(testast.Assert)
    def print_assert(self, ast):
        self.indent()
        expr = getattr(ast, 'expr', None)
        if expr is not None:
            self.write(f'assert {expr}')
            return
        self.write("assert ")
        self.skip_indent_until_write = True
        self.print_node(ast.condition)
        timeout = getattr(ast, 'timeout', None)
        if timeout is not None and str(timeout) != "None":
            self.write(f' timeout {timeout}')
        xfail_expr = getattr(ast, 'xfail_expr', None)
        if xfail_expr is not None and str(xfail_expr) != "False":
            self.write(f' xfail {xfail_expr}')

    @dispatch(testast.Jump)
    def print_jump(self, ast):
        self.indent()
        self.write(f'jump {ast.target}')

    @dispatch(testast.Call)
    def print_call(self, ast):
        self.indent()
        self.write(f'call {ast.target}')

    @dispatch(testast.Action)
    def print_action(self, ast):
        self.indent()
        self.write(f'run {ast.expr}')

    @dispatch(testast.Pause)
    def print_pause(self, ast):
        self.indent()
        self.write(f'pause {ast.expr}')

    @dispatch(testast.Label)
    def print_label(self, ast):
        self.indent()
        self.write(f'label {ast.name}')

    @dispatch(testast.Eval)
    def print_eval(self, ast):
        self.write(f'eval {ast.expr}')

    @dispatch(testast.Not)
    def print_not(self, ast):
        self.write("not ")
        self.skip_indent_until_write = True
        self.print_node(ast.condition)

    @dispatch(testast.And)
    def print_and(self, ast):
        self.write("(")
        self.print_node(ast.left)
        self.write(" and ")
        self.skip_indent_until_write = True
        self.print_node(ast.right)
        self.write(")")

    @dispatch(testast.Or)
    def print_or(self, ast):
        self.write("(")
        self.print_node(ast.left)
        self.write(" or ")
        self.skip_indent_until_write = True
        self.print_node(ast.right)
        self.write(")")

    @dispatch(testast.TextSelector)
    def print_text_selector(self, ast):
        self.print_selector(ast)

    @dispatch(testast.DisplayableSelector)
    def print_displayable_selector(self, ast):
        self.print_selector(ast)

    @dispatch(testast.Type)
    def print_type(self, ast):
        self.indent()
        text = getattr(ast, 'text_expr', None)
        if text is None:
            text = getattr(ast, 'text', None)
        keys = getattr(ast, 'keys', None)
        if keys is not None:
            if len(keys[0]) == 1:
                self.write(f'type "{string_escape("".join(keys))}"')
            else:
                self.write(f'type {keys[0]}')
        elif text is not None:
            if not text.startswith(('"', "'")):
                text = f'"{string_escape(text)}"'
            self.write(f'type {text}')
        else:
            self.write("type")
        selector = getattr(ast, 'selector', None)
        if selector is not None:
            self.write(" ")
            self.print_selector(selector)
        position = getattr(ast, 'position', None)
        if position is not None:
            self.write(f' pos {position}')

    @dispatch(testast.Drag)
    def print_drag(self, ast):
        self.indent()
        points = getattr(ast, 'points', None)
        if points is not None:
            self.write(f'drag {points}')
        else:
            start_point = getattr(ast, 'start_point', None)
            end_point = getattr(ast, 'end_point', None)
            self.write("drag ")
            if start_point is not None:
                self.print_selector_driven(start_point)
            self.write(" to ")
            self.skip_indent_until_write = True
            if end_point is not None:
                self.print_selector_driven(end_point)
        button = getattr(ast, 'button_expr', getattr(ast, 'button', 1))
        if str(button) != "1":
            self.write(f' button {button}')
        steps = getattr(ast, 'steps_expr', getattr(ast, 'steps', 10))
        if str(steps) != "10":
            self.write(f' steps {steps}')

    @dispatch(testast.Move)
    def print_move(self, ast):
        self.indent()
        position = getattr(ast, 'position', None)
        selector = getattr(ast, 'selector', None)
        if position is not None:
            self.write(f'move {position}')
        elif selector is not None:
            self.write("move ")
            self.print_selector(selector)
        else:
            self.write("move")

    @dispatch(testast.Advance)
    def print_advance(self, ast):
        self.indent()
        self.write("advance")
        if getattr(ast, 'fast', False):
            self.write(" fast")

    @dispatch(testast.Exit)
    def print_exit(self, ast):
        self.indent()
        self.write("exit")

    @dispatch(testast.Click)
    def print_click(self, ast):
        self.indent()
        selector = getattr(ast, 'selector', None)
        pattern = getattr(ast, 'pattern', None)
        if type(selector).__name__ == "TextSelector":
            self.write(f'click "{string_escape(selector.pattern)}"')
        elif type(selector).__name__ == "DisplayableSelector":
            self.write("click ")
            self.print_selector(selector)
        elif pattern is not None:
            self.write(f'click "{string_escape(pattern)}"')
        else:
            self.write("click")
        button = getattr(ast, 'button_expr', getattr(ast, 'button', 1))
        if str(button) != "1":
            self.write(f' button {button}')
        position = getattr(ast, 'position', None)
        if position is not None:
            self.write(f' pos {position}')
        if getattr(ast, 'always', False):
            self.write(" always")

    @dispatch(testast.Scroll)
    def print_scroll(self, ast):
        self.indent()
        selector = getattr(ast, 'selector', None)
        pattern = getattr(ast, 'pattern', None)
        if type(selector).__name__ == "TextSelector":
            self.write(f'scroll "{string_escape(selector.pattern)}"')
        elif pattern is not None:
            self.write(f'scroll "{string_escape(pattern)}"')
        elif selector is not None:
            self.write("scroll ")
            self.print_selector(selector)
        else:
            self.write("scroll")
        amount = getattr(ast, 'amount_expr', getattr(ast, 'amount', 1))
        if str(amount) != "1":
            self.write(f' amount {amount}')

    @dispatch(testast.Keysym)
    def print_keysym(self, ast):
        self.indent()
        keysym = getattr(ast, 'keysym_expr', getattr(ast, 'keysym', None))
        if keysym is not None and not keysym.startswith(('"', "'")):
            keysym = f'"{string_escape(keysym)}"'
        self.write(f'keysym {keysym}')
        selector = getattr(ast, 'selector', None)
        if selector is not None:
            self.write(" ")
            self.print_selector(selector)
        position = getattr(ast, 'position', None)
        if position is not None:
            self.write(f' pos {position}')

    @dispatch(testast.Until)
    def print_until(self, ast):
        if hasattr(ast.right, 'linenumber'):
            # We don't have our own line number, and it's not guaranteed that left has a line
            # number. Go to right's line number now since we can't go to it after we print
            # left.
            self.advance_to_line(ast.right.linenumber)
        self.print_node(ast.left)
        self.write(" until ")
        self.skip_indent_until_write = True
        self.print_node(ast.right)
        timeout = getattr(ast, 'timeout', None)
        if timeout is not None and str(timeout) != "None":
            self.write(f" timeout {timeout}")

    _Repeat = getattr(testast, "Repeat", None)
    if _Repeat is not None:
        @dispatch(_Repeat)
        def print_repeat(self, ast):
            self.print_node(ast.left)
            self.write(f" repeat {ast.count_expr}")
            timeout = getattr(ast, 'timeout', None)
            if timeout is not None and str(timeout) != "None":
                self.write(f" timeout {timeout}")
