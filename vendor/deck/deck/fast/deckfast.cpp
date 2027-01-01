// deckfast: the command-hook floor for what Claude Code runs as a command: SessionStart, PreCompact, the status line
// (and every hook under --command-hooks).
// A Python start costs ~8 ms before Deck does anything; this binary starts in ~1 ms, posts stdin to the live link
// (/hook/<event>) and prints the answer. When the link is down or answers oddly, it runs the Python hook instead
// with the same stdin, so nothing is lost. Build: deck fast build  (g++/clang++/cl; no libraries).
//   deckfast EVENT TOKEN_FILE PORT -- FALLBACK COMMAND...
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <ctime>
#include <sys/stat.h>
#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <tlhelp32.h>
#pragma comment(lib, "ws2_32.lib")
typedef SOCKET sock_t;
#define CLOSE closesocket
#define POPEN _popen
#define PCLOSE _pclose
#else
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <sys/select.h>
#include <fcntl.h>
#include <errno.h>
#include <unistd.h>
typedef int sock_t;
#define CLOSE close
#define POPEN popen
#define PCLOSE pclose
#endif

static std::string slurp(FILE* f) {
    std::string s;
    char buf[65536];
    size_t n;
    while ((n = fread(buf, 1, sizeof buf, f)) > 0) s.append(buf, n);
    return s;
}

static unsigned long parent_pid() {  // the shell Claude Code started this hook in; Deck walks up to claude from it
#ifdef _WIN32
    DWORD me = GetCurrentProcessId(), parent = 0;
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) return 0;
    PROCESSENTRY32 e;
    e.dwSize = sizeof e;
    for (BOOL ok = Process32First(snap, &e); ok; ok = Process32Next(snap, &e))
        if (e.th32ProcessID == me) { parent = e.th32ParentProcessID; break; }
    CloseHandle(snap);
    return parent;
#else
    return (unsigned long)getppid();
#endif
}

enum { DOWN, ODD, OK };  // DOWN: nothing listens; ODD: something answered, not as expected (Python knows more)

static int ask(const std::string& event, const std::string& token, int port, const std::string& body, std::string& out,
               int wait_ms) {
#ifdef _WIN32
    WSADATA w;
    if (WSAStartup(MAKEWORD(2, 2), &w)) return ODD;
#endif
    sock_t s = socket(AF_INET, SOCK_STREAM, 0);
#ifdef _WIN32
    if (s == INVALID_SOCKET) return ODD;
    DWORD ms = (DWORD)wait_ms;
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, (const char*)&ms, sizeof ms);
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, (const char*)&ms, sizeof ms);
#else
    if (s < 0) return ODD;
    timeval tv{wait_ms / 1000, (wait_ms % 1000) * 1000};
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof tv);
#endif
    int one = 1;
    setsockopt(s, IPPROTO_TCP, TCP_NODELAY, (const char*)&one, sizeof one);
    sockaddr_in a{};
    a.sin_family = AF_INET;
    a.sin_port = htons((unsigned short)port);
    a.sin_addr.s_addr = htonl(0x7f000001);  // loopback only: the token never leaves this machine
    // Connect with a 250 ms cap: on Windows a closed loopback port is not refused at once, the SYN is retried for
    // about 2 s, and the status line would hang that long every time the link is down.
#ifdef _WIN32
    u_long nb = 1;
    ioctlsocket(s, FIONBIO, &nb);
    int rc = connect(s, (sockaddr*)&a, sizeof a);
    if (rc != 0 && WSAGetLastError() != WSAEWOULDBLOCK) { CLOSE(s); return DOWN; }
#else
    int fl = fcntl(s, F_GETFL, 0);
    fcntl(s, F_SETFL, fl | O_NONBLOCK);
    int rc = connect(s, (sockaddr*)&a, sizeof a);
    if (rc != 0 && errno != EINPROGRESS) { CLOSE(s); return DOWN; }
#endif
    if (rc != 0) {
        fd_set wr, ex;
        FD_ZERO(&wr);
        FD_ZERO(&ex);
        FD_SET(s, &wr);
        FD_SET(s, &ex);
        timeval cap{0, 250000};
        if (select((int)s + 1, nullptr, &wr, &ex, &cap) <= 0 || FD_ISSET(s, &ex)) { CLOSE(s); return DOWN; }
        int err = 0;
        socklen_t len = sizeof err;
        getsockopt(s, SOL_SOCKET, SO_ERROR, (char*)&err, &len);
        if (err) { CLOSE(s); return DOWN; }
    }
#ifdef _WIN32
    nb = 0;
    ioctlsocket(s, FIONBIO, &nb);
#else
    fcntl(s, F_SETFL, fl);
#endif
    std::string req = "POST /hook/" + event + " HTTP/1.0\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                      "X-Deck-Token: " + token + "\r\nX-Deck-PPID: " + std::to_string(parent_pid()) +
                      "\r\nContent-Length: " + std::to_string(body.size()) + "\r\n\r\n" + body;
    for (size_t sent = 0; sent < req.size();) {
        int k = send(s, req.data() + sent, (int)(req.size() - sent), 0);
        if (k <= 0) { CLOSE(s); return ODD; }
        sent += (size_t)k;
    }
    std::string resp;
    char buf[65536];
    int k;
    while ((k = recv(s, buf, sizeof buf, 0)) > 0) resp.append(buf, (size_t)k);
    CLOSE(s);
    if (resp.compare(0, 12, "HTTP/1.0 200") != 0 && resp.compare(0, 12, "HTTP/1.1 200") != 0) return ODD;
    size_t at = resp.find("\r\n\r\n");
    if (at == std::string::npos) return ODD;
    out = resp.substr(at + 4);
    return OK;
}

static bool recently_down(const std::string& token_file) {  // the Python hooks' mark: link down, no retry for 60 s
    std::string dir = token_file;
    size_t cut = dir.find_last_of("/\\");
    dir = cut == std::string::npos ? std::string(".") : dir.substr(0, cut);
    struct stat st;
    const char* r = getenv("DECK_LIVE_RETRY");
    long retry = r && atol(r) > 0 ? atol(r) : 60;
    return stat((dir + "/live_down").c_str(), &st) == 0 && time(nullptr) - st.st_mtime < retry;
}

int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "deckfast EVENT TOKEN_FILE PORT -- FALLBACK...\n"); return 0; }
    std::string event = argv[1], token;
    bool status = event == "statusline";
    if (FILE* t = fopen(argv[2], "rb")) { token = slurp(t); fclose(t); }
    while (!token.empty() && (token.back() == '\n' || token.back() == '\r' || token.back() == ' ')) token.pop_back();
    std::string body = slurp(stdin), out;
    if (const char* env = getenv("DECK_LIVE_TOKEN")) if (*env) token = env;  // the hooks' env wins, as in Python
    // A link elsewhere (DECK_LIVE_URL not this loopback port): only the Python hook can reach it; ask it.
    const char* url = getenv("DECK_LIVE_URL");
    std::string here = std::string(":") + argv[3];
    bool elsewhere = url && *url && !((strstr(url, "127.0.0.1") || strstr(url, "localhost")) &&
                                      std::string(url).find(here) != std::string::npos);
    int got = DOWN;
    if (!elsewhere && !token.empty() && !(status && recently_down(argv[2])))  // a status line never waits on a dead link
        got = ask(event, token, atoi(argv[3]), body, out, status ? 300 : 3000);
    if (got == OK) {
        fwrite(out.data(), 1, out.size(), stdout);
        return 0;
    }
    if (status && got == DOWN && !elsewhere) {  // no Python start for a line redrawn in a moment; SessionStart starts it
        fputs("deck: live link off", stdout);
        return 0;
    }
    std::string cmd;  // the link is down: the Python hook starts it and answers this one
    for (int i = 4; i < argc; i++) {
        if (i == 4 && !strcmp(argv[i], "--")) continue;
        if (!cmd.empty()) cmd += ' ';
        cmd += argv[i];
    }
    if (cmd.empty()) return 0;
    FILE* p = POPEN(cmd.c_str(), "w");
    if (!p) return 0;
    fwrite(body.data(), 1, body.size(), p);
    return PCLOSE(p) == 0 ? 0 : 0;  // a hook never fails Claude
}
