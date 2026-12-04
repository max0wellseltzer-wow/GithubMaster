// ghm: every native plugin hook in one program. `ghm <name> [args] < event.json` runs the hook ported from
// <name>.py and prints its answer, as `python <name>.py` would. `ghm --list` prints the names it holds, one a
// line: run.sh reads that list to pick native or Python for each hook. `ghm --from-person < event.json` prints
// {"person": the prompt as a hook would read it}: parity.py holds it to hookkit.py's. Written by hand; see README.md.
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
    if (found == kit::hooks().end() && args[0] != "--from-person") return 0;
    try {
        std::string text((std::istreambuf_iterator<char>(std::cin)), std::istreambuf_iterator<char>());
        kit::Json ev = text.empty() || !kit::utf8_ok(text) ? kit::Json::object() : kit::parse(text);   // not UTF-8: {} (hookkit.py event)
        if (!ev.is_obj()) ev = kit::Json::object();
        if (found == kit::hooks().end()) {               // parity.py's probe: what hookkit.py's prompt() gives
            kit::Json said = kit::Json::object();
            said.set("person", kit::prompt(ev));
            std::cout << kit::dump(said) << "\n";
            return 0;
        }
        kit::Json answer = found->second(ev, std::vector<std::string>(args.begin() + 1, args.end()));
        if (answer.kind != kit::Json::Null) std::cout << kit::dump(answer) << "\n";
    } catch (...) {
    }
    return 0;
}
