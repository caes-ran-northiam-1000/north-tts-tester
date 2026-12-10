import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import subprocess
import sys


class TTSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Local Text to Speech")
        self.root.geometry("760x570")

        self.engine = tk.StringVar(value="Piper")
        self.text_file = tk.StringVar()
        self.output_file = tk.StringVar()
        self.piper_exe = tk.StringVar()
        self.piper_model = tk.StringVar()
        self.kokoro_voice = tk.StringVar(value="af_heart")
        self.kokoro_lang = tk.StringVar(value="a")
        self.status = tk.StringVar(value="Ready")

        self._build_ui()

    def _build_ui(self):
        pad = {"padx": 8, "pady": 5}

        top = ttk.Frame(self.root)
        top.pack(fill="x", **pad)

        ttk.Label(top, text="Engine:").pack(side="left")
        engine_box = ttk.Combobox(
            top, textvariable=self.engine, values=["Piper", "Kokoro"],
            state="readonly", width=12
        )
        engine_box.pack(side="left", padx=6)
        engine_box.bind("<<ComboboxSelected>>", self._show_engine_options)

        ttk.Button(top, text="Browse text file…",
                   command=self._browse_text).pack(side="left", padx=8)
        ttk.Entry(top, textvariable=self.text_file).pack(
            side="left", fill="x", expand=True
        )

        ttk.Label(self.root, text="Text (paste here, or load a .txt file):").pack(
            anchor="w", **pad
        )
        self.text_box = tk.Text(self.root, height=15, wrap="word")
        self.text_box.pack(fill="both", expand=True, padx=8)

        self.options = ttk.LabelFrame(self.root, text="Engine settings")
        self.options.pack(fill="x", **pad)
        self._show_engine_options()

        output_row = ttk.Frame(self.root)
        output_row.pack(fill="x", **pad)
        ttk.Label(output_row, text="Save WAV as:").pack(side="left")
        ttk.Entry(output_row, textvariable=self.output_file).pack(
            side="left", fill="x", expand=True, padx=6
        )
        ttk.Button(output_row, text="Browse…",
                   command=self._browse_output).pack(side="left")

        bottom = ttk.Frame(self.root)
        bottom.pack(fill="x", **pad)
        self.generate_button = ttk.Button(
            bottom, text="Generate WAV", command=self._start_generation
        )
        self.generate_button.pack(side="left")
        ttk.Label(bottom, textvariable=self.status).pack(side="left", padx=12)

    def _show_engine_options(self, _event=None):
        for child in self.options.winfo_children():
            child.destroy()

        if self.engine.get() == "Piper":
            self._path_row(self.options, "Piper executable:", self.piper_exe,
                           self._browse_piper)
            self._path_row(self.options, "Piper voice model (.onnx):",
                           self.piper_model, self._browse_model)
            ttk.Label(
                self.options,
                text="Keep the matching .onnx.json voice config beside the model."
            ).grid(row=2, column=0, columnspan=3, sticky="w", padx=6, pady=4)
        else:
            ttk.Label(self.options, text="Kokoro language code:").grid(
                row=0, column=0, sticky="w", padx=6, pady=4
            )
            ttk.Entry(self.options, textvariable=self.kokoro_lang, width=12).grid(
                row=0, column=1, sticky="w", padx=6, pady=4
            )
            ttk.Label(self.options, text="Voice ID:").grid(
                row=1, column=0, sticky="w", padx=6, pady=4
            )
            ttk.Entry(self.options, textvariable=self.kokoro_voice, width=20).grid(
                row=1, column=1, sticky="w", padx=6, pady=4
            )
            ttk.Label(
                self.options,
                text="Example: language a + voice af_heart (American English)."
            ).grid(row=2, column=0, columnspan=3, sticky="w", padx=6, pady=4)

    def _path_row(self, parent, label, variable, browse_command):
        row = len(parent.winfo_children())
        ttk.Label(parent, text=label).grid(
            row=row, column=0, sticky="w", padx=6, pady=4
        )
        ttk.Entry(parent, textvariable=variable, width=55).grid(
            row=row, column=1, sticky="ew", padx=6, pady=4
        )
        ttk.Button(parent, text="Browse…", command=browse_command).grid(
            row=row, column=2, padx=6, pady=4
        )
        parent.columnconfigure(1, weight=1)

    def _browse_text(self):
        path = filedialog.askopenfilename(
            title="Choose text file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if path:
            try:
                text = Path(path).read_text(encoding="utf-8")
                self.text_box.delete("1.0", "end")
                self.text_box.insert("1.0", text)
                self.text_file.set(path)
            except Exception as exc:
                messagebox.showerror("Could not open file", str(exc))

    def _browse_output(self):
        path = filedialog.asksaveasfilename(
            title="Save generated speech",
            defaultextension=".wav",
            filetypes=[("WAV audio", "*.wav")]
        )
        if path:
            self.output_file.set(path)

    def _browse_piper(self):
        path = filedialog.askopenfilename(title="Choose Piper executable")
        if path:
            self.piper_exe.set(path)

    def _browse_model(self):
        path = filedialog.askopenfilename(
            title="Choose Piper ONNX voice model",
            filetypes=[("ONNX models", "*.onnx"), ("All files", "*.*")]
        )
        if path:
            self.piper_model.set(path)

    def _start_generation(self):
        text = self.text_box.get("1.0", "end").strip()
        output = self.output_file.get().strip()

        if not text:
            messagebox.showwarning("Missing text", "Paste text or load a text file.")
            return
        if not output:
            messagebox.showwarning("Missing output", "Choose where to save the WAV.")
            return

        self.generate_button.config(state="disabled")
        self.status.set("Generating…")
        threading.Thread(
            target=self._generate, args=(text, output), daemon=True
        ).start()

    def _generate(self, text, output):
        try:
            if self.engine.get() == "Piper":
                self._generate_piper(text, output)
            else:
                self._generate_kokoro(text, output)
            self.root.after(0, self._done, output)
        except Exception as exc:
            self.root.after(0, self._failed, str(exc))

    def _generate_piper(self, text, output):
        exe = self.piper_exe.get().strip()
        model = self.piper_model.get().strip()
        if not exe or not Path(exe).is_file():
            raise FileNotFoundError("Choose a valid Piper executable.")
        if not model or not Path(model).is_file():
            raise FileNotFoundError("Choose a valid Piper .onnx voice model.")

        # Piper reads the text from stdin and writes the WAV to the given file.
        command = [exe, "--model", model, "--output_file", output]
        result = subprocess.run(
            command, input=text, text=True, capture_output=True
        )
        if result.returncode != 0:
            details = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(
                "Piper failed. Check that the matching .onnx.json config "
                "is beside the model.\n\n" + details
            )

    def _generate_kokoro(self, text, output):
        try:
            import numpy as np
            import soundfile as sf
            from kokoro import KPipeline
        except ImportError as exc:
            raise RuntimeError(
                "Kokoro needs the 'kokoro', 'soundfile', and 'numpy' packages "
                "installed in this Python environment."
            ) from exc

        language = self.kokoro_lang.get().strip()
        voice = self.kokoro_voice.get().strip()
        pipeline = KPipeline(lang_code=language)
        chunks = [audio for _, _, audio in pipeline(text, voice=voice)]
        if not chunks:
            raise RuntimeError("Kokoro returned no audio.")
        sf.write(output, np.concatenate(chunks), 24000)

    def _done(self, output):
        self.generate_button.config(state="normal")
        self.status.set("Done")
        messagebox.showinfo("Finished", f"Audio saved to:\n{output}")

    def _failed(self, error):
        self.generate_button.config(state="normal")
        self.status.set("Error")
        messagebox.showerror("Generation failed", error)


if __name__ == "__main__":
    root = tk.Tk()
    TTSApp(root)
    root.mainloop()
