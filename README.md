<p align="center">
  <img src="docs/assets/hero.svg" width="100%" alt="blood-bag. Your files, inside your Blood program. Point it at a folder, ship one binary.">
</p>

<p align="center">
  <a href="https://github.com/jramirez-codes/blood-bag/actions/workflows/ci.yml"><img src="https://github.com/jramirez-codes/blood-bag/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status"></a>
  <a href="https://blood-lang.org"><img src="https://img.shields.io/badge/written_in-Blood_0.0.28-dc1f3a?style=flat-square&labelColor=0a0a0a" alt="Written in Blood 0.0.28"></a>
  <img src="https://img.shields.io/badge/status-early_development-dc1f3a?style=flat-square&labelColor=0a0a0a" alt="Status: early development">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-dc1f3a?style=flat-square&labelColor=0a0a0a" alt="MIT license"></a>
</p>

**blood-bag** puts a folder of files inside your [Blood](https://blood-lang.org) program: web pages, images, templates, licence
texts. You ship one binary, and nothing can go missing next to it.

> [!WARNING]
> **Early development.** Version 0.1 is new, and Blood itself is pre-alpha: both will change. Tested on x86_64 Linux only.

## How it works

<p align="center">
  <img src="docs/assets/steps.svg" width="100%" alt="Five steps: pick a folder, generate Blood code, check in CI that it is current, build, ship one binary.">
</p>

1. **Folder.** Say which files you want in a small config.
2. **Gen.** `blood-bag gen` turns them into ordinary Blood source files.
3. **Check.** `blood-bag check` fails in CI when a file changed and the generated code didn't.
4. **Build.** `blood build`, as always. There are no plugins and no C code.
5. **Ship.** One binary with the files inside.

## Start

Build the command. You need [Blood](https://blood-lang.org) 0.0.28:

```sh
git clone https://github.com/jramirez-codes/blood-bag
cd blood-bag
blood build blood_bag.main --release -o blood-bag   # put it somewhere on your PATH
```

Then, in the folder of your own `package.blood`, with your files in `assets/`:

```sh
blood pkg add https://github.com/jramirez-codes/blood-bag.git --branch main --path bag
blood-bag init assets   # writes the config, blood-bag.json
blood-bag gen           # writes the Blood code, into embedded/assets
```

And use them:

```blood
namespace app

pub fn main() -> u8 fails { bag.Error } {
    let page = assets.text("index.html")?
    let logo = assets.bytes("logo.png")?
    provide { std.sys.Host } { std.sys.Stdio.eprintln("${page.len()} and ${logo.len()} bytes") }
    0
}
```

A path that isn't there is an error you handle, never a crash. Run `blood-bag gen` again when a file changes.

<img src="docs/assets/pulse.svg" width="100%" alt="">

An independent community project, not part of Blood. Written in Blood, much of it by AI agents.

## What you get

| Feature | What it does |
|---|---|
| **Whole folders** | look files up by path, or list a folder |
| **Names the compiler knows** | a misspelled or deleted file fails the build |
| **Big files** | split for you, past Blood's limit of 1 MiB for one constant |
| **Compression** | kept only when it makes a file clearly smaller |
| **Web serving** | file types, browser caching and byte ranges, in a package of its own |
| **Development mode** | reads from disk, so an edit shows without a rebuild |
| **Build details** | put the version or Git commit in the program |
| **No powers needed** | the library declares `caps: []` |

## API

```blood
assets.text("index.html")?          // a str, not copied
assets.bytes("logo.png")?           // a Vec<u8>
assets.names.logo_png().bytes()?    // doesn't compile if logo.png is gone
assets.under("css")                 // the files below a folder, or assets.files() for all

let logo = assets.file("logo.png")?
logo.mime                           // also path, len, hash (BLAKE3) and is_text
logo.each_chunk { chunk => .. }?    // reads a big file in pieces, without copying it
```

The config, every call and all limits are in the [reference](docs/reference.md).

## Check in CI

```sh
blood-bag check
```

It fails and names the files if something was added, changed or removed since `gen`, or if generated code was edited by hand.

## Serve over HTTP

`bag_http` answers requests of Blood's `http` package, with the right type, `304`, byte ranges and gzip:

```blood
layer Site: http.App needs { bag.Files } {
    fn routes(mut _b: http.RouterBuilder) {}
    fn handle(mut req: http.Request) -> http.Response { bag_http.respond(req) }
}

pub fn main() -> u8 fails { std.sys.IoError, http.RouteConflict } {
    provide { std.sys.Host, assets.Embedded, Site } { http.serve(8080)? }
    0
}
```

Add it with `--path http --name bag_http`. Blood's `http` asks for many capabilities, and your package has to grant them:
copy them from the [example](examples/site/package.blood) and the `grants` in [workspace.blood](workspace.blood).
[examples/site](examples/site) is a whole server in one binary.

## Development mode

Reads the files from disk, so that an edit shows without a rebuild. Set `"dev": true` in `blood-bag.json`, add the package with
`--path disk --name bag_dev --caps Fs`, and give your program a second `main`:

```blood
namespace app.dev

pub fn main() -> u8 fails { bag.Error, bag_dev.ReleaseBuild } {
    provide { std.sys.Host, bag_dev.Disk(assets.disk(".")?) } { app.serve()? }
    0
}
```

Your code reads through the service `bag.Files`, as in `bag.Files.text("index.html")?`, and each `main` picks where the files come
from. In a release build `disk` fails, so development mode can't be shipped by accident.

## Build details

Name them in `blood-bag.json`, as in `"values": { "commit": "unknown" }`, and set them when you generate:

```sh
blood-bag gen --define commit=$(git rev-parse HEAD)
```

`assets.values.COMMIT` is then a constant. `check` ignores what the values are.

## What it costs

A bigger binary, a longer build, and a step before the build.

| Embedded | Stored | Build | Binary | Start |
|---|---|---|---|---|
| nothing | | 0.9 s | 0.12 MB | 1.6 ms |
| 1 MB | plain | 1.4 s | 1.22 MB | 1.5 ms |
| 1 MB | compressed | 1.4 s | 0.80 MB | 1.7 ms |
| 5 MB | plain | 2.7 s | 5.22 MB | 1.7 ms |
| 5 MB | compressed | 2.7 s | 3.09 MB | 1.6 ms |
| 20 MB | plain | 6.9 s | 20.22 MB | 1.6 ms |
| 20 MB | compressed | 4.4 s | 11.70 MB | 1.6 ms |

One run of `dev/measure` on an AMD Ryzen 9 6900HX, x86_64 Linux, Blood 0.0.28 in Docker. Half of the bytes are random, as in images,
and half are text that packs well. "Build" is a release build with an empty cache. "Start" runs a program that reads one small file.

## When not to use it

- **Files that change after you ship**, such as uploads or user settings. Read those from disk.
- **Very large files**, such as videos. The binary grows by their size.
- **If you can't add a step before the build.** Blood runs no package code during a build, so `blood-bag gen` has to run first, or
  you commit what it writes.

## Develop

You need Docker. `dev/blood test` runs the tests with the pinned compiler. `dev/roundtrip` embeds awkward files and compares every
byte, and `dev/readme` runs the steps above.

## License

[MIT](LICENSE)

<sub>The artwork is original. Its lettering uses Anton and IBM Plex Mono (SIL Open Font License).</sub>
