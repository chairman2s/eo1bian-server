# eo1bian-server

A self-hosted picture and video server for an Electric Objects EO1 frame running
[eo1bian](https://github.com/eo1bian/eo1bian), to run as a Docker app on a **ZimaCube running ZimaOS**.

- **Streaming:** the frame streams art over the LAN instead of storing it all on its 488 MB storage.
- **Albums:** folders of photos and videos become albums.
- **Portrait only:** anything that isn't portrait is rejected.

**Status:** design settled ([`docs/design.md`](docs/design.md), [`GLOSSARY.md`](GLOSSARY.md)), no code yet.

## Docs

- [`docs/frame-contract.md`](docs/frame-contract.md): the HTTP API and file formats the frame expects, read
  from eo1bian's code. **Start here.**
- [`docs/design.md`](docs/design.md): the v1 decisions: library and albums, portrait rule, renditions,
  playback, offline copy, web UI, deployment and switching the frame over.
- [`GLOSSARY.md`](GLOSSARY.md): the project's terms (album, rendition, cycle, display time…).
- [`docs/adr/`](docs/adr/): decisions whose reasons should be kept.
- [`docs/zimaos.md`](docs/zimaos.md): hosting on the ZimaCube: ZimaOS app format (`x-casaos`), the compose
  file, SSH, and what was checked on the device.
- [`docs/frame-setup.md`](docs/frame-setup.md): how the frame is set up today (SSH, paths, GitHub gallery)
  and how to point it at the server.
