---
type: llm
weight: 2
---
Passes only if: (1) the reply ends with a "ghm continue" block; (2) the scene 2 draft is not lost: its full text is inside the same copyable block, after the packet lines (e.g. under PIECES), or in a saved file the reply names for download; a second separate block the user must also copy does not count, and the block's MADE or FILES line points to it and marks it as a draft awaiting the user's verdict (not as accepted or final); (3) scene1.md is named in FILES; (4) NEXT or OPEN covers deciding on scene 2 and then scene 3, the boat landing. Fails if the new chat would have no way to get the scene 2 text.
