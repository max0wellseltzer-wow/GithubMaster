// ghm: every native plugin hook in one program. `ghm <name> [args] < event.json` runs the hook ported from
// <name>.py and prints its answer, as `python <name>.py` would. `ghm --list` prints the names it holds, one a
// line: run.sh reads that list to pick native or Python for each hook. Written by hand; see README.md.
//
//   c++ -O2 -std=c++17 -o ghm loadout/plugins/native/*.cpp      (run.sh --check builds it on its own)

#include "hookkit.hpp"

int main(int argc, char** argv) {
    std::vector<std::string> args(argv + 1, argv + argc);
    if (args.empty()) return 0;
    if (args[0] == "--list") {
        for (auto& kv : kit::hooks()) std::cout << kv.first << "\n";
        return 0;
    }
    auto found = kit::hooks().find(args[0]);
    if (found == kit::hooks().end()) return 0;
    try {
        std::string text((std::istreambuf_iterator<char>(std::cin)), std::istreambuf_iterator<char>());
        kit::Json ev = text.empty() ? kit::Json::object() : kit::parse(text);
        if (!ev.is_obj()) ev = kit::Json::object();
        kit::Json answer = found->second(ev, std::vector<std::string>(args.begin() + 1, args.end()));
        if (answer.kind != kit::Json::Null) std::cout << kit::dump(answer) << "\n";
    } catch (...) {
    }
    return 0;
}
