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
> **Early development.** Version 0.1 is still being built, so the steps below don't work yet.

<!-- PIPELINE: remove the warning above when every step below was run and works. -->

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

<!-- PIPELINE: how to install the command and add the package, exactly as tested from a separate project. -->

```sh
blood-bag init assets   # writes the config
blood-bag gen           # writes the Blood code
```

<!-- PIPELINE: make this match the final API, and compile it in CI. -->

```blood
let page = assets.text("index.html")?
let logo = assets.bytes("logo.png")?
```

A path that isn't there is an error you handle, never a crash.

<img src="docs/assets/pulse.svg" width="100%" alt="">

An independent community project, not part of Blood. Written in Blood, much of it by AI agents.

## What you get

Planned for 0.1:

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

<!-- PIPELINE: delete every row that isn't in this version, and the "Planned" line. Then add the sections API, Serve over HTTP, Development mode, Build details and Check in CI. -->

## What it costs

A bigger binary and a longer build. Measured numbers come with 0.1.

<!-- PIPELINE: table from the measurement script: 1, 5 and 20 MB, plain and compressed: build time, binary size, start time. Name the machine and the Blood version. -->

## When not to use it

- **Files that change after you ship**, such as uploads or user settings. Read those from disk.
- **Very large files**, such as videos. The binary grows by their size.
- **If you can't add a step before the build.** Blood runs no package code during a build, so `blood-bag gen` has to run first, or
  you commit what it writes.

## Develop

You need Docker. `dev/blood test` runs the tests with the pinned compiler.

## License

[MIT](LICENSE)

<sub>The artwork is original. Its lettering uses Anton and IBM Plex Mono (SIL Open Font License).</sub>
