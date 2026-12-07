// Web UI and API: GET / (gzipped single page), WebSocket /ws (status push
// at ~5 Hz and on change, commands in), REST under /api/.
#pragma once

namespace web {
void begin();
void loop();
}  // namespace web
