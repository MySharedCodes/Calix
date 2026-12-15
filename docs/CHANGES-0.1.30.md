# Calix 0.1.30

- Export CIX notebooks to Word or PDF with typeset equations, text and existing results. In Word, the equations remain editable. Exports can retain the Wolfram input.
- Copy plots to the clipboard or save them as PNG. Animated results export the current frame.
- The standard build ships without the built-in AI exercise importer or its model. External applications can still use the calculation CLI and API.
- The standard Windows package excludes the Intel runtime. Its optional PDE module can solve sparse systems using SciPy's SuperLU where oneMKL is unavailable. The installer is unsigned.
