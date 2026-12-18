# Installed plugins

Notepad++ reads plugins when it starts. A DLL copied while the editor is open stays invisible until the next start. The open file is kept by session restore.

User plugins live in `%APPDATA%\Notepad++\plugins\<Folder>\<Plugin>.dll`. The plugins that ship with the editor live under `C:\Program Files\Notepad++\plugins`. Coloring for Rust, TOML, YAML, XML, and JSON is built in. Markdown coloring is the preinstalled user-defined language. The plugins below add commands, checks, and language servers on top of that coloring.

## Language server

NppLspClient 0.0.40 is the client. Its config folder is `%APPDATA%\Notepad++\plugins\Config\NppLspClient\`. Two files are there: `NppLspClient.toml` and `NppLspClientConfig.toml`. Both list Marksman and rust-analyzer. If Plugins > NppLspClient > Open configuration shows a file without the Rust block, copy the `[lspservers.rust]` section from the other file.

Restart Notepad++ after a new DLL or a config edit. Then open a project with View > Folder as Workspace so the server sees the whole tree. For Rust that folder is the one that contains `Cargo.toml`. For notes, a `.marksman.toml` in the folder does the same job.

### Marksman 2026-02-08

Binary: `%LOCALAPPDATA%\Marksman\marksman.exe`. It starts when the file language is Markdown or "Markdown (preinstalled)". You get completion, go to definition, references, rename, and diagnostics, including `[[wiki links]]`. `plugin_ops(operation="markdown_lsp")` reports the binary, the DLL, and whether the config file exists.

### rust-analyzer 1.100.1

Binary: `%USERPROFILE%\.cargo\bin\rust-analyzer.exe`. It starts for the Rust language. You get completion, diagnostics, and go to definition. The args in the config are empty, and the server starts on its own.

### rustnpp 1.0.2

This is the Cargo menu, published 2024-03-10. Use it to build or run the Cargo project, or the open `.rs` file. It is not a language server. rust-analyzer is the one that understands the code.

## Markdown view

### Markdown Features 1.0.1

Menu: Plugins > Markdown Features. Open a `.md` file.

- `Ctrl+Shift+M` toggles the rendered GitHub-flavored view.
- `Ctrl+Shift+O` opens the heading outline. Click a heading to jump.
- Format, lists, tables, links, export, and cleanup are in that same menu.
- `Ctrl+Shift+T` formats the table under the caret.
- Check Links lists broken local links and anchors with line numbers.

The plugin needs the Microsoft Edge WebView2 runtime, which ships with Windows 11. Settings are under Plugins > Markdown Features > Settings. Marksman still does the language-server work. This plugin draws the page.

## Review

### ComparePlus 3.0

Menu: Plugins > ComparePlus.

1. Open the older file and choose Set as First to Compare.
2. Open the newer file and choose Compare.
3. Previous Diff Block and Next Diff Block move through the changes. First Diff Block and Last Diff Block jump to the ends. Clear Active Compare closes the pair.

The new file opens in the right pane. `compare_ops` posts those menu commands. Both paths have to sit inside `NOTEPADPP_MCP_ALLOWED_DIRS` (Documents, unless that variable is set). `diff_buffer` stays a text unified diff.

### DSpellCheck 1.5

Menu: Plugins > DSpellCheck. Misspellings are underlined. The install zip is the DLL only, so the first step in the plugin menu is to download a Hunspell dictionary. You can check several languages at once, add a word to the user dictionary, or limit checking to comments and strings in code.

## Structured text

### TomlLint 1.3.0

Lints TOML 1.0 while you type and can align the `=` signs. The built-in `toml` lexer already colors `.toml` files. `linting_ops(operation="toml")` parses TOML in the MCP, separate from this plugin.

### File Tools 1.3.1.7

Menu name: File Tools (catalog name Datamodder File Tools). Tidy and validate YAML without stripping comments. Convert among YAML, JSON, and CSV. The built-in `yaml` lexer already colors `.yml` and `.yaml`. `linting_ops(operation="yaml")` is the MCP-side check.

### XML Tools 3.1.1.13

Menu: Plugins > XML Tools. Check well-formedness, pretty-print, show the path of the current tag, and run an XPath expression. Validation can use an XSD or a DTD. The plugin uses MSXML.

### JSON Tools

Ships with Notepad++. Menu: Plugins > JSON Tools. Format the current JSON and query it. `linting_ops(operation="json")` is the MCP-side parse.

## Files

### Explorer 1.9.9

Menu: Plugins > Explorer. A folder tree inside the editor. Double-click a file to open it. Folder as Workspace is a separate Notepad++ command (View menu). Explorer does not by itself tell Marksman or rust-analyzer where the project root is.

### HEX-Editor 0.9.14

Menu: Plugins > HEX-Editor. Shows the current file as bytes. Use it when the file is not text.

## Shipped with the editor, and one older user plugin

- **NppExport** exports the current file to HTML or RTF.
- **MIME Tools** encodes and decodes Base64 and quoted-printable.
- **Converter** converts between text encodings and hex.
- **Elastic Tabstops** was already in the user plugin folder. It keeps tab-separated columns aligned while you edit.
