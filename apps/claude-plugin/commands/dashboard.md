---
description: Open the GithubMaster dashboard in the browser (also works on a phone on the same network)
argument-hint: [--lan]
allowed-tools: Bash(ghm:*)
---
Tell the user to run this in their own terminal, because it keeps running until stopped:

    ghm serve $ARGUMENTS

It prints an address with a token; opening it shows every tracked workspace's health, the stack builder, usage
charts and the programs. With --lan, a phone on the same Wi-Fi can open the address too and add it to its home
screen (anyone with the address can run GithubMaster there, so keep it private).
