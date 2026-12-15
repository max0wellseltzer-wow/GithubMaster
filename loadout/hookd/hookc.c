/* hookc: the warm hook client. `hookc PYTHON [-S -B ...] SCRIPT.py [ARGS]` behaves as `PYTHON [-S -B ...] SCRIPT.py
 * [ARGS]`: it hands argv, cwd, an env hash and its own fds 0/1/2 to the session's hook server (hookd.py) over a Unix
 * socket, and exits with the code the server's forked child exited with. No server, another environment, a refusal
 * or any fault before the child starts: it execs PYTHON exactly as the hook ran before. With no server it also starts
 * one, detached, for the next hook. Built by `python -B loadout/hookd/hookd.py build`; hookc.py is the same in Python.
 * The env hash, socket path and message here must match hookd.py's (its selftest runs both clients). */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>

extern char **environ;
static char **py;                       /* argv+1: what a plain run execs */
static volatile pid_t child = 0;

static void cold(void) {
    execvp(py[0], py);
    fprintf(stderr, "hookc: %s: %s\n", py[0], strerror(errno));
    _exit(127);
}

static int cmp(const void *a, const void *b) { return strcmp(*(char *const *)a, *(char *const *)b); }

static uint64_t fnv(uint64_t h, const char *s, size_t n) {
    for (size_t i = 0; i < n; i++) { h ^= (unsigned char)s[i]; h *= 0x100000001b3ULL; }
    return h;
}

/* FNV-1a 64 over PYTHON, NUL, then every NAME=VALUE in byte order, each followed by NUL */
static uint64_t env_hash(void) {
    size_t n = 0;
    while (environ[n]) n++;
    char **sorted = malloc((n + 1) * sizeof *sorted);
    if (!sorted) cold();
    memcpy(sorted, environ, n * sizeof *sorted);
    qsort(sorted, n, sizeof *sorted, cmp);
    uint64_t h = fnv(0xcbf29ce484222325ULL, py[0], strlen(py[0]) + 1);
    for (size_t i = 0; i < n; i++) h = fnv(h, sorted[i], strlen(sorted[i]) + 1);
    free(sorted);
    return h;
}

static void on_signal(int sig) { if (child > 0) kill(child, sig); }

/* one line from the server, without its newline; -1 if it closed first */
static int line(int fd, char *buf, size_t size) {
    size_t n = 0;
    while (n + 1 < size) {
        ssize_t got = read(fd, buf + n, 1);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) return -1;
        if (buf[n] == '\n') { buf[n] = 0; return 0; }
        n++;
    }
    return -1;
}

/* the server, detached from this hook's session and pipes: PYTHON FLAGS hookd.py --serve PYTHON TAG */
static void start_server(const char *dir, char **flags, int nflags, const char *tag) {
    char hookd[4096];
    if (snprintf(hookd, sizeof hookd, "%s/hookd.py", dir) >= (int)sizeof hookd || nflags > 8) return;
    pid_t pid = fork();
    if (pid != 0) { if (pid > 0) while (waitpid(pid, NULL, 0) < 0 && errno == EINTR) {} return; }
    setsid();
    if (fork() != 0) _exit(0);
    int null = open("/dev/null", O_RDWR);
    for (int fd = 0; fd < 3; fd++) dup2(null, fd);
    for (int fd = 3; fd < 1024; fd++) close(fd);
    char *args[16];
    int a = 0;
    args[a++] = py[0];
    for (int i = 0; i < nflags; i++) args[a++] = flags[i];
    args[a++] = hookd; args[a++] = "--serve"; args[a++] = py[0]; args[a++] = (char *)tag; args[a] = NULL;
    execvp(py[0], args);
    _exit(127);
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: hookc PYTHON [FLAGS] SCRIPT.py [ARGS]\n"); return 2; }
    py = argv + 1;
    const char *off = getenv("GHM_HOOKD");
    if (off && strcmp(off, "0") == 0) cold();
    /* flags: each -[SBEsI]+; then the script, a .py file */
    char tag[64] = "";
    int i = 2;
    for (; i < argc && argv[i][0] == '-'; i++) {
        if (!argv[i][1] || strspn(argv[i] + 1, "SBEsI") != strlen(argv[i] + 1)) cold();
        if (strlen(tag) + strlen(argv[i] + 1) >= sizeof tag) cold();
        strcat(tag, argv[i] + 1);
    }
    if (i >= argc) cold();
    size_t sl = strlen(argv[i]);
    if (sl < 4 || strcmp(argv[i] + sl - 3, ".py") != 0 || !tag[0]) cold();
    int nflags = i - 2;

    char here[4096], cwd[4096], path[sizeof(((struct sockaddr_un *)0)->sun_path)];
    snprintf(here, sizeof here, "%s", argv[0]);
    char *slash = strrchr(here, '/');
    if (!slash) cold();
    *slash = 0;
    if (!getcwd(cwd, sizeof cwd)) cold();
    const char *tmp = getenv("TMPDIR");
    char base[4096];
    snprintf(base, sizeof base, "%s", tmp && *tmp ? tmp : "/tmp");
    for (size_t n = strlen(base); n > 0 && base[n - 1] == '/'; n--) base[n - 1] = 0;
    char hash[17];
    snprintf(hash, sizeof hash, "%016llx", (unsigned long long)env_hash());
    if (snprintf(path, sizeof path, "%s/ghm-hookd-%u/%s-%s.sock", base, (unsigned)getuid(), tag, hash) >= (int)sizeof path)
        cold();
    /* the folder must be this user's own and closed to others, or nothing in it is trusted */
    char folder[sizeof path];
    snprintf(folder, sizeof folder, "%s", path);
    *strrchr(folder, '/') = 0;
    struct stat st;
    if (lstat(folder, &st) != 0) { start_server(here, argv + 2, nflags, tag); cold(); }
    if (!S_ISDIR(st.st_mode) || st.st_uid != getuid() || (st.st_mode & 077)) cold();
    int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0) cold();
    struct sockaddr_un addr = {.sun_family = AF_UNIX};
    snprintf(addr.sun_path, sizeof addr.sun_path, "%s", path);
    if (connect(fd, (struct sockaddr *)&addr, sizeof addr) != 0) {
        int why = errno;
        close(fd);
        if (why == ENOENT || why == ECONNREFUSED) start_server(here, argv + 2, nflags, tag);
        cold();
    }
    /* the message: 4-byte big-endian length, then NUL-ended fields: GHMD1, hash, tag, cwd, PYTHON, FLAGS, SCRIPT, ARGS */
    size_t len = 6 + 17 + strlen(tag) + 1 + strlen(cwd) + 1;
    for (int k = 1; k < argc; k++) len += strlen(argv[k]) + 1;
    if (len > (1u << 20)) { close(fd); cold(); }
    char *msg = malloc(4 + len), *p = msg + 4;
    if (!msg) cold();
    msg[0] = len >> 24; msg[1] = len >> 16; msg[2] = len >> 8; msg[3] = len;
#define PUT(s) do { size_t m = strlen(s) + 1; memcpy(p, s, m); p += m; } while (0)
    PUT("GHMD1"); PUT(hash); PUT(tag); PUT(cwd);
    for (int k = 1; k < argc; k++) PUT(argv[k]);
    int fds[3] = {0, 1, 2};
    char control[CMSG_SPACE(sizeof fds)];
    memset(control, 0, sizeof control);
    struct iovec iov = {msg, 4 + len};
    struct msghdr mh = {.msg_iov = &iov, .msg_iovlen = 1, .msg_control = control, .msg_controllen = sizeof control};
    struct cmsghdr *c = CMSG_FIRSTHDR(&mh);
    c->cmsg_level = SOL_SOCKET; c->cmsg_type = SCM_RIGHTS; c->cmsg_len = CMSG_LEN(sizeof fds);
    memcpy(CMSG_DATA(c), fds, sizeof fds);
    ssize_t sent = sendmsg(fd, &mh, MSG_NOSIGNAL);
    size_t done = sent > 0 ? (size_t)sent : 0;
    while (sent > 0 && done < 4 + len) {
        sent = send(fd, msg + done, 4 + len - done, MSG_NOSIGNAL);
        if (sent > 0) done += sent;
    }
    free(msg);
    char reply[64];
    if (done < 4 + len || line(fd, reply, sizeof reply) != 0 || strncmp(reply, "pid ", 4) != 0) { close(fd); cold(); }
    /* the child runs from here: a signal this client gets is passed on to it; if this client is killed, the server
     * sees the socket close and kills the child */
    struct sigaction sa;
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;
    sa.sa_flags = SA_RESTART;
    int pass[] = {SIGTERM, SIGINT, SIGHUP, SIGQUIT, SIGUSR1, SIGUSR2};
    child = (pid_t)atol(reply + 4);
    for (size_t k = 0; k < sizeof pass / sizeof *pass; k++) sigaction(pass[k], &sa, NULL);
    if (line(fd, reply, sizeof reply) != 0 || strncmp(reply, "exit ", 5) != 0) {
        fprintf(stderr, "hookc: the hook server stopped before the hook ended\n");
        return 1;
    }
    int code = atoi(reply + 5);
    if (code < 0) {                     /* the child died of a signal: so does this client, as python's exit shows it */
        signal(-code, SIG_DFL);
        kill(getpid(), -code);
        return 128 - code;
    }
    return code;
}
