# Nand2Tetris VM Translator (Chapters 7 & 8)

本專案為 Nand2Tetris 第 7 章與第 8 章的虛擬機翻譯器（VM Translator），使用 Python 實作，可將 `.vm` 檔案或包含多個 `.vm` 檔案的資料夾翻譯為 Hack 組合語言（`.asm`）。

## 功能支援

- **第 7 章（Stack Arithmetic & Memory Access）：**
  - 算術與邏輯指令：`add`, `sub`, `neg`, `eq`, `gt`, `lt`, `and`, `or`, `not`
  - 記憶體區段：`local`, `argument`, `this`, `that`, `constant`, `static`, `pointer`, `temp`
- **第 8 章（Program Control & Function Calling）：**
  - 程式流程控制：`label`, `goto`, `if-goto`
  - 函式定義與呼叫：`function`, `call`, `return`
  - Bootstrap 啟動程式碼：當輸入為資料夾且包含 `Sys.vm` 或多個 `.vm` 檔案時，自動初始化 `SP = 256` 並呼叫 `Sys.init 0`

## 使用方式

### 翻譯單一 `.vm` 檔案
```bash
python VMTranslator.py SimpleAdd.vm