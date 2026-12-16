import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


class DotfileTests(unittest.TestCase):
    def test_zsh_syntax(self) -> None:
        zsh = shutil.which("zsh")
        self.assertIsNotNone(zsh, "zsh is required")
        assert zsh is not None
        result = subprocess.run([zsh, "-n", str(ROOT / ".zshrc")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_lua_files_compile_without_executing_config(self) -> None:
        nvim = shutil.which("nvim")
        self.assertIsNotNone(nvim, "Neovim is required")
        assert nvim is not None
        files = sorted((ROOT / ".config/nvim").rglob("*.lua"))
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            with self.subTest(path=path.relative_to(ROOT)):
                expression = f"assert(loadfile({json.dumps(str(path))}))"
                result = subprocess.run(
                    [nvim, "--headless", "-u", "NONE", "-i", "NONE", "-n", "-c", f"lua {expression}", "-c", "qa!"],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_json_toml_and_git_config_syntax(self) -> None:
        json_files = sorted((ROOT / ".config").rglob("*.json"))
        toml_files = sorted((ROOT / ".config").rglob("*.toml"))
        self.assertGreaterEqual(len(json_files), 1)
        self.assertGreaterEqual(len(toml_files), 1)
        for path in json_files:
            with self.subTest(path=path.relative_to(ROOT)):
                json.loads(path.read_text(encoding="utf-8"))
        for path in toml_files:
            with self.subTest(path=path.relative_to(ROOT)):
                with path.open("rb") as handle:
                    tomllib.load(handle)
        with tempfile.TemporaryDirectory() as home:
            env = os.environ.copy()
            env.update({"HOME": home, "GIT_CONFIG_NOSYSTEM": "1"})
            result = subprocess.run(
                ["git", "config", "--file", str(ROOT / ".gitconfig"), "--list"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_optional_local_hooks_are_present_and_ordered(self) -> None:
        hooks = {
            ".zshrc": "~/.config/ubuntu-setup/zshrc",
            ".gitconfig": "~/.config/ubuntu-setup/gitconfig",
            ".config/nvim/init.lua": "~/.config/ubuntu-setup/nvim.lua",
            ".config/tmux/tmux.conf": "$HOME/.config/ubuntu-setup/tmux.conf",
        }
        for path, hook in hooks.items():
            with self.subTest(path=path):
                self.assertIn(hook, read(path))
        zsh_lines = [line for line in read(".zshrc").splitlines() if line.strip()]
        self.assertIn("source ~/.config/ubuntu-setup/zshrc", zsh_lines[-1])
        tmux_lines = [line for line in read(".config/tmux/tmux.conf").splitlines() if line.strip()]
        self.assertIn("source-file $HOME/.config/ubuntu-setup/tmux.conf", tmux_lines[-1])
        self.assertIn("~/.config/ubuntu-setup/p10k.zsh", read(".zshrc"))
        init = read(".config/nvim/init.lua")
        self.assertGreater(init.index("ubuntu-setup/nvim.lua"), init.index('require("plugins")'))

    def test_zsh_paths_aliases_and_venv_safety(self) -> None:
        zshrc = read(".zshrc")
        self.assertIn("typeset -U path PATH", zshrc)
        self.assertRegex(zshrc, r"path=\([^\n]*\$path[^\n]*\)")
        self.assertNotRegex(zshrc, r"(?m)^\s*source\s+.*(?:\.venv|venv_name)")
        self.assertNotIn('source "$venv_name/bin/activate"', zshrc)
        self.assertIn("alias up='sudo apt update && sudo apt upgrade -y'", zshrc)
        self.assertIn("alias upy='UV_NO_MODIFY_PATH=1 uv self update && uv tool upgrade --all'", zshrc)
        self.assertIn("mktemp", zshrc)
        self.assertRegex(zshrc, r"(?m)^\s*mv\s+.*\$cache")

    def test_git_config_defers_personal_settings(self) -> None:
        config = read(".gitconfig")
        self.assertNotIn("[user]", config)
        self.assertNotIn("[gpg]", config)
        self.assertNotIn("gpgSign", config)
        self.assertNotIn("pruneTags", config)
        self.assertNotIn("/usr/bin/gh", config)
        self.assertEqual(config.count("helper = !gh auth git-credential"), 2)

    def test_neovim_safety_and_inlay_hints(self) -> None:
        autocmds = read(".config/nvim/lua/autocmds.lua")
        self.assertIn('vim.cmd("silent update")', autocmds)
        self.assertIn('"FocusLost"', autocmds)
        self.assertNotIn('"BufLeave"', autocmds)
        self.assertIn("vim.bo.modified", autocmds)
        self.assertIn("vim.bo.readonly", autocmds)
        plugins = read(".config/nvim/lua/plugins.lua")
        self.assertIn("vim.v.shell_error", plugins)
        self.assertIn('\nvim.opt.rtp:prepend(lazypath)\n\nrequire("lazy").setup', plugins)
        self.assertNotIn("inlay_hints = { enabled = true }", plugins)
        self.assertIn('supports_method("textDocument/inlayHint"', plugins)
        self.assertIn("vim.lsp.inlay_hint.enable(true, { bufnr = args.buf })", plugins)

    def test_runtime_state_is_outside_checkout(self) -> None:
        zshrc = read(".zshrc")
        tmux = read(".config/tmux/tmux.conf")
        plugins = read(".config/nvim/lua/plugins.lua")
        for content in (zshrc, tmux, plugins):
            self.assertNotIn("~/dotfiles", content)
            self.assertNotIn("$HOME/dotfiles", content)
        self.assertIn('XDG_DATA_HOME', zshrc)
        self.assertIn('XDG_CACHE_HOME', zshrc)
        self.assertIn('stdpath("data")', plugins)
        self.assertIn("$HOME/.local/share/tmux/plugins", tmux)
        self.assertNotIn("TMUX_PLUGIN_MANAGER_PATH '~", tmux)
        self.assertNotIn("~/.config/tmux/plugins", tmux)
        self.assertIn("catppuccin/tmux#v2.1.0", tmux)
        self.assertNotRegex(tmux, r"(?m)^run ")

    def test_neovim_autosave_preserves_forced_discard(self) -> None:
        nvim = shutil.which("nvim")
        self.assertIsNotNone(nvim, "Neovim is required")
        assert nvim is not None
        autocmds = ROOT / ".config/nvim/lua/autocmds.lua"
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            discarded = base / "discarded.txt"
            discarded.write_text("original\n", encoding="utf-8")
            result = subprocess.run(
                [
                    nvim,
                    "--headless",
                    "-u",
                    "NONE",
                    "-i",
                    "NONE",
                    "-n",
                    str(discarded),
                    "-c",
                    f"lua dofile({json.dumps(str(autocmds))})",
                    "-c",
                    "call setline(1, 'changed')",
                    "-c",
                    "bd!",
                    "-c",
                    "qa!",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(discarded.read_text(encoding="utf-8"), "original\n")

            focused = base / "focused.txt"
            focused.write_text("original\n", encoding="utf-8")
            result = subprocess.run(
                [
                    nvim,
                    "--headless",
                    "-u",
                    "NONE",
                    "-i",
                    "NONE",
                    "-n",
                    str(focused),
                    "-c",
                    f"lua dofile({json.dumps(str(autocmds))})",
                    "-c",
                    "call setline(1, 'changed')",
                    "-c",
                    "doautocmd FocusLost",
                    "-c",
                    "qa!",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(focused.read_text(encoding="utf-8"), "changed\n")

    def test_zinit_incomplete_clone_fails_soft(self) -> None:
        zsh = shutil.which("zsh")
        self.assertIsNotNone(zsh, "zsh is required")
        assert zsh is not None
        zshrc = read(".zshrc")
        snippet = zshrc[zshrc.index("ZINIT_HOME="):zshrc.index("# 4. HISTORY")]
        for partial_git in (False, True):
            with self.subTest(partial_git=partial_git), tempfile.TemporaryDirectory() as temporary:
                base = Path(temporary)
                zinit = base / "data/zinit/zinit.git"
                (zinit / ".git" if partial_git else zinit).mkdir(parents=True)
                bin_dir = base / "bin"
                bin_dir.mkdir()
                git = bin_dir / "git"
                git.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
                git.chmod(git.stat().st_mode | stat.S_IXUSR)
                snippet_path = base / "zinit-section.zsh"
                snippet_path.write_text(snippet, encoding="utf-8")
                env = os.environ.copy()
                env.update({
                    "HOME": str(base),
                    "XDG_DATA_HOME": str(base / "data"),
                    "PATH": str(bin_dir) + os.pathsep + os.defpath,
                })
                result = subprocess.run(
                    [zsh, "-f", "-c", f"source {shlex.quote(str(snippet_path))}\nprint -r -- ZSH_STILL_OK"],
                    capture_output=True,
                    text=True,
                    env=env,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), "ZSH_STILL_OK")
                self.assertIn("Zinit is unavailable", result.stderr)

    def test_tmux_plugin_path_expands_home(self) -> None:
        tmux = shutil.which("tmux")
        self.assertIsNotNone(tmux, "tmux is required")
        assert tmux is not None
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            home = base / "home"
            socket_dir = base / "tmp"
            home.mkdir()
            socket_dir.mkdir()
            scripts = [
                home / ".local/share/tmux/plugins/tpm/tpm",
                home / ".local/share/tmux/plugins/tpm/bin/install_plugins",
                home / ".local/share/tmux/plugins/tmux/catppuccin.tmux",
            ]
            for script in scripts:
                script.parent.mkdir(parents=True, exist_ok=True)
                script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
                script.chmod(script.stat().st_mode | stat.S_IXUSR)
            local_dir = home / ".config/ubuntu-setup"
            local_dir.mkdir(parents=True)
            (local_dir / "tmux.conf").write_text("set-option -g @local_probe loaded\n", encoding="utf-8")
            env = os.environ.copy()
            env.update({"HOME": str(home), "TMUX_TMPDIR": str(socket_dir)})
            env.pop("TMUX", None)
            socket = f"dotfiles-probe-{os.getpid()}"
            try:
                result = subprocess.run(
                    [tmux, "-L", socket, "-f", str(ROOT / ".config/tmux/tmux.conf"), "new-session", "-d", "-s", "probe"],
                    cwd=base,
                    env=env,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                plugin_path = subprocess.run(
                    [tmux, "-L", socket, "show-environment", "-g", "TMUX_PLUGIN_MANAGER_PATH"],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.strip()
                self.assertEqual(plugin_path, f"TMUX_PLUGIN_MANAGER_PATH={home}/.local/share/tmux/plugins")
                local_probe = subprocess.run(
                    [tmux, "-L", socket, "show-options", "-gv", "@local_probe"],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                ).stdout.strip()
                self.assertEqual(local_probe, "loaded")
                self.assertFalse((base / "~").exists())
            finally:
                subprocess.run([tmux, "-L", socket, "kill-server"], env=env, capture_output=True)

    def test_shell_integration_cache_refreshes_and_preserves_good_cache(self) -> None:
        zsh = shutil.which("zsh")
        self.assertIsNotNone(zsh, "zsh is required")
        assert zsh is not None
        zshrc = read(".zshrc")
        start = zshrc.index("EVAL_CACHE_DIR=")
        end = zshrc.index("# 9.", start)
        snippet = zshrc[start:end]
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            bin_dir = base / "bin"
            cache_dir = base / "cache"
            bin_dir.mkdir()
            cache_dir.mkdir()
            snippet_path = base / "cache-section.zsh"
            snippet_path.write_text(snippet, encoding="utf-8")
            stale = cache_dir / "zsh_evals" / "zoxide.zsh"
            stale.parent.mkdir()
            stale.write_text("typeset -g ZOXIDE_TEST_CACHE=must-not-load\n", encoding="utf-8")
            fzf = bin_dir / "fzf"

            def install_fzf(body: str, timestamp: int) -> None:
                fzf.write_text("#!/bin/sh\n" + body, encoding="utf-8")
                fzf.chmod(fzf.stat().st_mode | stat.S_IXUSR)
                os.utime(fzf, (timestamp, timestamp))

            def run_cache() -> subprocess.CompletedProcess[str]:
                env = os.environ.copy()
                env.update({
                    "HOME": str(base),
                    "XDG_CACHE_HOME": str(cache_dir),
                    "PATH": str(bin_dir) + os.pathsep + os.defpath,
                })
                script = (
                    f"source {shlex.quote(str(snippet_path))}\n"
                    "print -r -- ${FZF_TEST_CACHE:-missing}\n"
                    "[[ -z ${ZOXIDE_TEST_CACHE:-} ]]\n"
                )
                return subprocess.run([zsh, "-f", "-c", script], capture_output=True, text=True, env=env)

            install_fzf("printf '%s\\n' 'typeset -g FZF_TEST_CACHE=first'\n", 1_700_000_000)
            result = run_cache()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "first")

            install_fzf("printf '%s\\n' 'typeset -g FZF_TEST_CACHE=broken'\nexit 1\n", 1_800_000_000)
            result = run_cache()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "first")
            self.assertEqual(list(stale.parent.glob("fzf.zsh.*")), [])

            install_fzf("printf '%s\\n' 'typeset -g FZF_TEST_CACHE=second'\n", 1_900_000_000)
            result = run_cache()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "second")
            self.assertFalse((stale.parent / "uv.zsh").exists())
            self.assertFalse((stale.parent / "herdr.zsh").exists())


    def test_p10k_local_override_reloads_after_sourcing(self) -> None:
        zsh = shutil.which("zsh")
        self.assertIsNotNone(zsh, "zsh is required")
        assert zsh is not None
        zshrc = read(".zshrc")
        base_marker = "[[ ! -r ~/.p10k.zsh ]] || source ~/.p10k.zsh"
        override_marker = "[[ ! -r ~/.config/ubuntu-setup/p10k.zsh ]] || source ~/.config/ubuntu-setup/p10k.zsh"
        reload_index = zshrc.index("p10k reload")
        reload_line_start = zshrc.rindex("\n", 0, reload_index) + 1
        reload_line_end = zshrc.index("\n", reload_index)
        self.assertLess(zshrc.index(base_marker), zshrc.index(override_marker))
        self.assertLess(zshrc.index(override_marker), reload_line_start)
        reload_line = zshrc[reload_line_start:reload_line_end]
        self.assertIn("functions[p10k]", reload_line)
        self.assertIn("|| p10k reload", reload_line)
        snippet = zshrc[zshrc.index(base_marker):reload_line_end] + "\n"
        cases = [
            (True, ["base", "override", "reload"]),
            (False, ["base", "override"]),
        ]
        for defines_p10k, expected in cases:
            with self.subTest(defines_p10k=defines_p10k):
                with tempfile.TemporaryDirectory() as temporary:
                    home = Path(temporary)
                    config_dir = home / ".config/ubuntu-setup"
                    config_dir.mkdir(parents=True)
                    base_body = "print -r -- base\n"
                    if defines_p10k:
                        base_body += "p10k() { print -r -- reload; }\n"
                    (home / ".p10k.zsh").write_text(base_body, encoding="utf-8")
                    (config_dir / "p10k.zsh").write_text("print -r -- override\n", encoding="utf-8")
                    snippet_path = home / "p10k-snippet.zsh"
                    snippet_path.write_text(snippet, encoding="utf-8")
                    env = os.environ.copy()
                    env.update({"HOME": str(home)})
                    script = f"source {shlex.quote(str(snippet_path))}\nprint -r -- done\n"
                    result = subprocess.run([zsh, "-f", "-c", script], capture_output=True, text=True, env=env)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.splitlines(), [*expected, "done"])

    def test_stow_local_ignore_excludes_maintainer_files(self) -> None:
        expected_ignore = [
            r"\.git(/|$)",
            r"\.gitignore$",
            r"\.github(/|$)",
            r"README\.md$",
            r"examples(/|$)",
            r"tests(/|$)",
            r"\.stow-local-ignore$",
        ]
        self.assertEqual(read(".stow-local-ignore").splitlines(), expected_ignore)
        stow = shutil.which("stow")
        self.assertIsNotNone(stow, "stow is required")
        assert stow is not None
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / "home"
            home.mkdir()
            result = subprocess.run(
                [stow, "--no-folding", f"--dir={ROOT.parent}", f"--target={home}", ROOT.name],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for ignored in ("README.md", "examples", "tests", ".github", ".gitignore", ".stow-local-ignore", ".git"):
                with self.subTest(ignored=ignored):
                    target = home / ignored
                    self.assertFalse(target.exists() or target.is_symlink(), ignored)
            for linked in (".zshrc", ".gitconfig", "AGENTS.md", ".config/nvim/init.lua", ".config/tmux/tmux.conf"):
                with self.subTest(linked=linked):
                    target = home / linked
                    self.assertTrue(target.is_symlink(), linked)
                    self.assertEqual(target.resolve(), (ROOT / linked).resolve())
            for directory in (".config", ".config/nvim", ".config/tmux"):
                with self.subTest(directory=directory):
                    target = home / directory
                    self.assertTrue(target.is_dir() and not target.is_symlink(), directory)

if __name__ == "__main__":
    unittest.main()
