"""Running the analyzer as a child process, wired straight to this process
streams so that the progress display, the TUI and the MCP server over stdio all
keep working. Returns the exit code to hand back to the shell."""

import signal
import subprocess

FORWARDED_SIGNALS = [s for s in ("SIGINT", "SIGTERM", "SIGHUP") if hasattr(signal, s)]


class StartupError(Exception):
    pass


def run(binary, args, cwd=None, env=None):
    try:
        child = subprocess.Popen([binary] + list(args), cwd=cwd, env=env)
    except FileNotFoundError:
        raise StartupError('Could not start "{}": no such file.'.format(binary))
    except PermissionError:
        raise StartupError('Could not start "{}": the file is not executable.\nTry: chmod +x {}'.format(binary, binary))
    except OSError as error:
        raise StartupError('Could not start "{}": {}'.format(binary, error))

    # Ctrl+C already reaches the child through the terminal, but a signal sent
    # to the wrapper alone (a CI cancelling the job) must reach it too, and the
    # wrapper has to stay alive until the child is really gone.
    previous = {}

    def forward(signum, _frame):
        if child.poll() is None:
            try:
                child.send_signal(signum)
            except OSError:
                pass

    for name in FORWARDED_SIGNALS:
        signum = getattr(signal, name)
        try:
            previous[signum] = signal.signal(signum, forward)
        except (ValueError, OSError):
            # not the main thread, or a signal this platform will not let us catch
            pass

    try:
        while True:
            try:
                code = child.wait()
                break
            except KeyboardInterrupt:
                # the child got the interrupt too, keep waiting for it to leave
                continue
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)

    if code < 0:
        # killed by a signal: the convention shells use
        return 128 - code
    return code


