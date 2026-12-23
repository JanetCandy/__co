import sys
import os


class Parser:
    """解析 .vm 檔案，移除註解與空白行，並拆解指令。"""

    ARITHMETIC_COMMANDS = {
        'add', 'sub', 'neg', 'eq', 'gt', 'lt', 'and', 'or', 'not'
    }

    def __init__(self, filepath):
        self.commands = []
        self.current_command = None
        self.idx = -1

        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                # 移除 // 註解與頭尾空白
                clean_line = line.split('//')[0].strip()
                if clean_line:
                    self.commands.append(clean_line)

    def has_more_lines(self):
        return self.idx + 1 < len(self.commands)

    def advance(self):
        self.idx += 1
        self.current_command = self.commands[self.idx]

    def command_type(self):
        cmd = self.current_command.split()[0]
        if cmd in self.ARITHMETIC_COMMANDS:
            return 'C_ARITHMETIC'
        elif cmd == 'push':
            return 'C_PUSH'
        elif cmd == 'pop':
            return 'C_POP'
        elif cmd == 'label':
            return 'C_LABEL'
        elif cmd == 'goto':
            return 'C_GOTO'
        elif cmd == 'if-goto':
            return 'C_IF'
        elif cmd == 'function':
            return 'C_FUNCTION'
        elif cmd == 'return':
            return 'C_RETURN'
        elif cmd == 'call':
            return 'C_CALL'
        else:
            raise ValueError(f"未知的 VM 指令: {self.current_command}")

    def arg1(self):
        parts = self.current_command.split()
        if self.command_type() == 'C_ARITHMETIC':
            return parts[0]
        return parts[1]

    def arg2(self):
        parts = self.current_command.split()
        return int(parts[2])


class CodeWriter:
    """將解析後的 VM 指令翻譯為 Hack 組合語言 (.asm)。"""

    SEGMENT_POINTERS = {
        'local': 'LCL',
        'argument': 'ARG',
        'this': 'THIS',
        'that': 'THAT',
    }

    def __init__(self, output_path):
        self.file = open(output_path, 'w', encoding='utf-8')
        self.filename = ""
        self.current_function = ""
        self.label_counter = 0
        self.call_counter = 0

    def set_file_name(self, filename):
        # 取得不含副檔名的檔名，用於 static 變數命名
        self.filename = os.path.splitext(os.path.basename(filename))[0]

    def _write(self, lines):
        for line in lines:
            self.file.write(line + '\n')

    def write_init(self):
        """Bootstrap code: SP = 256, call Sys.init 0"""
        self._write([
            '// Bootstrap code',
            '@256',
            'D=A',
            '@SP',
            'M=D',
        ])
        self.write_call('Sys.init', 0)

    def write_arithmetic(self, command):
        self._write([f'// {command}'])
        if command in ('add', 'sub', 'and', 'or'):
            op = {'add': '+', 'sub': '-', 'and': '&', 'or': '|'}[command]
            self._write([
                '@SP',
                'AM=M-1',
                'D=M',
                'A=A-1',
                f'M=M{op}D',
            ])
        elif command in ('neg', 'not'):
            op = {'neg': '-', 'not': '!'}[command]
            self._write([
                '@SP',
                'A=M-1',
                f'M={op}M',
            ])
        elif command in ('eq', 'gt', 'lt'):
            jump = {'eq': 'JEQ', 'gt': 'JGT', 'lt': 'JLT'}[command]
            label_true = f'TRUE_{self.label_counter}'
            label_end = f'END_{self.label_counter}'
            self.label_counter += 1
            self._write([
                '@SP',
                'AM=M-1',
                'D=M',
                'A=A-1',
                'D=M-D',
                f'@{label_true}',
                f'D;{jump}',
                '@SP',
                'A=M-1',
                'M=0',
                f'@{label_end}',
                '0;JMP',
                f'({label_true})',
                '@SP',
                'A=M-1',
                'M=-1',
                f'({label_end})',
            ])

    def write_push_pop(self, command_type, segment, index):
        self._write([f'// {command_type} {segment} {index}'])

        if command_type == 'C_PUSH':
            if segment == 'constant':
                self._write([
                    f'@{index}',
                    'D=A',
                ])
            elif segment in self.SEGMENT_POINTERS:
                ptr = self.SEGMENT_POINTERS[segment]
                self._write([
                    f'@{ptr}',
                    'D=M',
                    f'@{index}',
                    'A=D+A',
                    'D=M',
                ])
            elif segment == 'temp':
                self._write([
                    f'@{5 + index}',
                    'D=M',
                ])
            elif segment == 'pointer':
                ptr = 'THIS' if index == 0 else 'THAT'
                self._write([
                    f'@{ptr}',
                    'D=M',
                ])
            elif segment == 'static':
                self._write([
                    f'@{self.filename}.{index}',
                    'D=M',
                ])
            # Push D onto stack
            self._write([
                '@SP',
                'A=M',
                'M=D',
                '@SP',
                'M=M+1',
            ])

        elif command_type == 'C_POP':
            if segment in self.SEGMENT_POINTERS:
                ptr = self.SEGMENT_POINTERS[segment]
                self._write([
                    f'@{ptr}',
                    'D=M',
                    f'@{index}',
                    'D=D+A',
                    '@R13',
                    'M=D',
                    '@SP',
                    'AM=M-1',
                    'D=M',
                    '@R13',
                    'A=M',
                    'M=D',
                ])
            elif segment == 'temp':
                self._write([
                    '@SP',
                    'AM=M-1',
                    'D=M',
                    f'@{5 + index}',
                    'M=D',
                ])
            elif segment == 'pointer':
                ptr = 'THIS' if index == 0 else 'THAT'
                self._write([
                    '@SP',
                    'AM=M-1',
                    'D=M',
                    f'@{ptr}',
                    'M=D',
                ])
            elif segment == 'static':
                self._write([
                    '@SP',
                    'AM=M-1',
                    'D=M',
                    f'@{self.filename}.{index}',
                    'M=D',
                ])

    def _format_label(self, label):
        if self.current_function:
            return f'{self.current_function}${label}'
        return label

    def write_label(self, label):
        full_label = self._format_label(label)
        self._write([
            f'// label {label}',
            f'({full_label})',
        ])

    def write_goto(self, label):
        full_label = self._format_label(label)
        self._write([
            f'// goto {label}',
            f'@{full_label}',
            '0;JMP',
        ])

    def write_if(self, label):
        full_label = self._format_label(label)
        self._write([
            f'// if-goto {label}',
            '@SP',
            'AM=M-1',
            'D=M',
            f'@{full_label}',
            'D;JNE',
        ])

    def write_function(self, function_name, n_vars):
        self.current_function = function_name
        self._write([
            f'// function {function_name} {n_vars}',
            f'({function_name})',
        ])
        for _ in range(n_vars):
            self._write([
                '@SP',
                'A=M',
                'M=0',
                '@SP',
                'M=M+1',
            ])

    def write_call(self, function_name, n_args):
        return_label = f'{function_name}$ret.{self.call_counter}'
        self.call_counter += 1
        self._write([
            f'// call {function_name} {n_args}',
            # push returnAddress
            f'@{return_label}',
            'D=A',
            '@SP',
            'A=M',
            'M=D',
            '@SP',
            'M=M+1',
        ])
        # push LCL, ARG, THIS, THAT
        for seg in ('LCL', 'ARG', 'THIS', 'THAT'):
            self._write([
                f'@{seg}',
                'D=M',
                '@SP',
                'A=M',
                'M=D',
                '@SP',
                'M=M+1',
            ])
        # ARG = SP - 5 - n_args
        # LCL = SP
        # goto function_name
        self._write([
            '@SP',
            'D=M',
            f'@{5 + n_args}',
            'D=D-A',
            '@ARG',
            'M=D',
            '@SP',
            'D=M',
            '@LCL',
            'M=D',
            f'@{function_name}',
            '0;JMP',
            f'({return_label})',
        ])

    def write_return(self):
        self._write([
            '// return',
            # FRAME (R13) = LCL
            '@LCL',
            'D=M',
            '@R13',
            'M=D',
            # RET (R14) = *(FRAME - 5)
            '@5',
            'A=D-A',
            'D=M',
            '@R14',
            'M=D',
            # *ARG = pop()
            '@SP',
            'AM=M-1',
            'D=M',
            '@ARG',
            'A=M',
            'M=D',
            # SP = ARG + 1
            '@ARG',
            'D=M+1',
            '@SP',
            'M=D',
        ])
        # THAT = *(FRAME-1), THIS = *(FRAME-2), ARG = *(FRAME-3), LCL = *(FRAME-4)
        for offset, seg in enumerate(('THAT', 'THIS', 'ARG', 'LCL'), start=1):
            self._write([
                '@R13',
                'D=M',
                f'@{offset}',
                'A=D-A',
                'D=M',
                f'@{seg}',
                'M=D',
            ])
        # goto RET
        self._write([
            '@R14',
            'A=M',
            '0;JMP',
        ])

    def close(self):
        self.file.close()


def translate_file(vm_path, writer):
    parser = Parser(vm_path)
    writer.set_file_name(vm_path)
    while parser.has_more_lines():
        parser.advance()
        cmd_type = parser.command_type()
        if cmd_type == 'C_ARITHMETIC':
            writer.write_arithmetic(parser.arg1())
        elif cmd_type in ('C_PUSH', 'C_POP'):
            writer.write_push_pop(cmd_type, parser.arg1(), parser.arg2())
        elif cmd_type == 'C_LABEL':
            writer.write_label(parser.arg1())
        elif cmd_type == 'C_GOTO':
            writer.write_goto(parser.arg1())
        elif cmd_type == 'C_IF':
            writer.write_if(parser.arg1())
        elif cmd_type == 'C_FUNCTION':
            writer.write_function(parser.arg1(), parser.arg2())
        elif cmd_type == 'C_CALL':
            writer.write_call(parser.arg1(), parser.arg2())
        elif cmd_type == 'C_RETURN':
            writer.write_return()


def main():
    if len(sys.argv) != 2:
        print("使用方式: python VMTranslator.py <file.vm | directory>")
        sys.exit(1)

    input_path = os.path.abspath(sys.argv[1])

    if os.path.isdir(input_path):
        dir_name = os.path.basename(input_path.rstrip(os.sep))
        output_path = os.path.join(input_path, f'{dir_name}.asm')
        vm_files = [
            os.path.join(input_path, f)
            for f in sorted(os.listdir(input_path))
            if f.endswith('.vm')
        ]
        # 如果資料夾內有多個檔案或包含 Sys.vm，則寫入 Bootstrap code
        needs_bootstrap = any(os.path.basename(f) == 'Sys.vm' for f in vm_files) or len(vm_files) > 1
    else:
        output_path = os.path.splitext(input_path)[0] + '.asm'
        vm_files = [input_path]
        needs_bootstrap = False

    writer = CodeWriter(output_path)
    if needs_bootstrap:
        writer.write_init()

    for vm_file in vm_files:
        translate_file(vm_file, writer)

    writer.close()
    print(f"翻譯完成！輸出檔案：{output_path}")


if __name__ == '__main__':
    main()