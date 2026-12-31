# Reference

The short version is in the [README](../README.md).

## `blood-bag.json`

It sits next to your `package.blood`. Only `folders` is required. A key that doesn't exist is an error, so a typo can't go unnoticed.

| Key | Default | What it does |
|---|---|---|
| `folders` | | the folders to embed. `"assets"`, or `{ "path": "web/dist", "at": "static" }` to put its files below `static/` |
| `include` | `["**"]` | a file is embedded if its path matches one of these ... |
| `exclude` | `[]` | ... and none of these |
| `hidden` | `false` | also embed files and folders whose name starts with a dot |
| `namespace` | the folder's name | the namespace of the generated code |
| `out` | `embedded/<namespace>` | where the generated code goes |
| `compress` | `false` | store a file with gzip when that saves at least a tenth and 512 bytes. `true` for every file, or a list of patterns for only those that match one |
| `dev` | `false` | generate `disk`, for development mode. `true` puts it into `out`. A library that others fetch needs a folder instead, see [below](#development-mode-in-a-library) |
| `max_total_mb` | `64` | refuse to embed more than this in total, up to 4096 |
| `values` | `{}` | the build details and what they are without a `--define` |

**The namespace** can't start with `std`, `blood`, `compiler`, `bag`, `bag_dev`, `bag_http`, `html`, `http`, `schedule` or `tls`: Blood
or a package that `bag_http` needs has that name. A folder called `html` gets `html_files`.

**Patterns** match the path inside the program, such as `static/site.css`. `*` is anything but `/`, `?` is one character, and `**`
is any number of folders. A pattern without `/`, such as `*.map`, matches the file name in every folder.

`compress` can be a list of patterns:

```json
"compress": ["*.js", "*.css", "data/**"]
```

This compresses scripts and style sheets in every folder, and everything below `data/`, where it saves enough. Other files are
stored as they are. An empty list is the same as `false`.

**Links** inside an embedded folder are followed. One that leads out of the folder is refused.

## The command

- `blood-bag init [FOLDER]` writes `blood-bag.json`. It doesn't replace one.
- `blood-bag gen [--define NAME=TEXT]...` writes the code. If nothing changed, it writes nothing. It only replaces or removes files
  it made itself. If it is stopped halfway, run it again. If `blood-bag.lock.json` was deleted, it knows its own files by the
  checksum in their second line, and refuses to replace one that was edited. Files from before there was a checksum are refused too:
  move or delete those.
- `blood-bag list` shows what `gen` would embed and writes nothing. It needs only the config and the files, so it works before the
  first `gen`. Each line has the path, the size, the stored size, and `compressed` if the file is stored with gzip. The last line has
  the totals. Sizes are in bytes. The stored size is what the contents take in your program: a text up to 8 MiB takes its own
  size, while longer texts, binary files and compressed data are stored as 8 characters for every 7 bytes. The code and the names around the contents are not counted.
  Files with the same contents are stored once, for the first of them. The others have a stored size of 0 and say
  `same contents as` with the path of the first, so the total counts them once.
- `blood-bag check` exits 1 and names each file that was added, changed or removed since `gen`, and each generated file that was
  edited by hand. Values given with `--define` make no difference. It also names `.blood` files in the output folder that `gen`
  didn't make: move or delete those, since `gen` leaves them alone.

The exit code is 0 for done, 1 for differences found by `check`, and 2 for a mistake in the command, the config or the files.

Commit the output folder, with its `blood-bag.lock.json`, or generate it before every build.

## The generated code

For the namespace `assets`:

| Call | Gives |
|---|---|
| `assets.text(path)` | the text as a `str`. Not copied, unless the file is compressed or over 8 MiB |
| `assets.bytes(path)` | the contents as a `Vec<u8>`, copied |
| `assets.file(path)` | the `bag.File` |
| `assets.files()` | every file, in order of its path |
| `assets.under("css")` | the files below a folder. Finds the first by binary search, so it builds only these files and a few more |
| `assets.names.index_html()` | the `bag.File` of `index.html`. If the file is gone, this doesn't compile |
| `assets.values.COMMIT` | a build detail, as a constant |
| `assets.Embedded` | the layer for `bag.Files`, see below |

The first three fail with `bag.Error`: `NotFound`, `NotText`, `Corrupt`, or in development mode `Unreadable`.

Function names are the path in lowercase with `_` for everything but letters and digits. `1.txt` becomes `_1_txt`, a keyword such as
`fn` becomes `fn_file`, and when two paths give the same name, the later one gets `_2`. The names are in `names.blood`.

A `bag.File` has `path`, `len`, `mime`, `hash` (BLAKE3, in hex), `is_text`, `gzip`, `pieces` (each chunk is a gzip member of its own, which
counts only with `gzip` and a body in `Chunks`) and `stored_len` (the length as stored, 0 if it isn't known), and:

| Call | Gives |
|---|---|
| `f.text()`, `f.bytes()` | as above |
| `f.each_chunk { chunk => .. }` | the contents, a binary file at most 1 MiB at a time. A compressed file comes unpacked, also at most 1 MiB at a time |
| `f.range(from, to)` | a part of the contents. Only the 1 MiB pieces it touches are read, and unpacked if the file is compressed |
| `f.stored()` | the contents as they are stored, which for a file with `gzip` is gzip |

A compressed file is stored in pieces: each 1 MiB of it is compressed on its own, and the pieces joined are one valid gzip stream. Code from
blood-bag 0.1.0 has one stream for the whole file: it still works, but every read unpacks all of it. Run `gen` again to get
pieces, and update `bag` first, since the new code doesn't compile with `bag` 0.1.0. If a piece is damaged, `each_chunk` fails with
`Corrupt` after it gave the pieces before it.

Files with the same contents, stored the same way, share them in the program. Each still has its own function, path and MIME type.

Code from this version of `blood-bag` calls `bag.under`, which `bag` 0.1.0 doesn't have, so update `bag` before you run `gen`. Older
generated code works with the new `bag`.

Text means valid UTF-8 without a NUL byte.

## `.gitattributes`

`gen` writes this file into the output folder, and into the `dev` folder if you name one:

```
* -text linguist-generated
```

Git then never changes line endings there, whatever `core.autocrlf` or a `.gitattributes` further up says, and GitHub collapses the
generated code in diffs. The file belongs to `gen` like the others: it is in `blood-bag.lock.json`, and `check` names it if it is
missing or was edited.

**If you have a `.gitattributes` of your own there**, `gen` leaves it alone, doesn't list it, and `check` passes. Make sure that it has
`* -text`. To get the one from `gen`, delete yours and run `gen` again. Yours is any that doesn't start with
`# Generated by blood-bag.`

**A project from before `gen` wrote this file** gets it on its next `gen`, which adds it to the lock too. Until then `check` says
`out of date`. Commit both files. A line such as `embedded/** -text` that you added by hand can go. An older `blood-bag` refuses the
new lock, so update it everywhere you run it, CI included.

## Development mode in a library

Blood refuses `dbg` in a fetched package, and `disk` needs it. So in a library that others fetch, `"dev": true` breaks `blood check` for
everyone who uses it. Name a folder in another member of your workspace instead. Who fetches the library doesn't get that member:

```
blood-bag.json       run blood-bag here
workspace.blood      members: ["lib", "devtools"]
lib/                 the library that others fetch, with files/ and embedded/assets/
devtools/            a program of your own, with embedded/
```

```json
{
  "folders": ["lib/files"],
  "namespace": "mylib.assets",
  "out": "lib/embedded/assets",
  "dev": "devtools/embedded"
}
```

- `disk` is then in the namespace with `_dev` at the end: `bag_dev.Disk(mylib.assets_dev.disk(".")?)`. The `"."` is the folder of
  `blood-bag.json`.
- `devtools` depends on `bag_dev`, on `bag` if it names it, and on the library. The library depends on `bag` only.
- The folder has a `blood-bag.lock.json` of its own. Commit both folders. `gen` and `check` cover both.
- The namespace has to start with the name of the library's package, here `mylib`: Blood refuses anything else in a fetched package.
- The folder is for generated code only, so name `devtools/embedded` and not `devtools`: `check` fails on every other `.blood` file in it.
  It must not overlap `out` or an embedded folder.
- If you rename the folder, or set `dev` to `true` or `false` again, delete the old one yourself. `gen` leaves it there, and `check`
  doesn't look at it any more.

## The service `bag.Files`

`bag.Files.text(path)`, `.bytes(path)`, `.file(path)`, `.files()` and `.under(dir)` do the same through a Blood service. Your `main`
picks where the files come from: `assets.Embedded`, or `bag_dev.Disk(..)` in development. `bag_http` uses this service too.

## `bag_http.respond`

```blood
bag_http.respond(req, bag_http.Options { prefix: "/static/", index: "", cache_control: "max-age=3600" })
```

| Option | Default | What it does |
|---|---|---|
| `prefix` | `"/"` | the part of the URL before the embedded path. Starts and ends with `/` |
| `index` | `"index.html"` | the file for a folder, `""` for none |
| `cache_control` | `"no-cache"` | the `Cache-Control` header, `""` for none. A URL with the file's hash has its own, see below |
| `fallback` | `""` | the embedded path of the page for paths that aren't embedded, `""` for none |
| `not_found` | `""` | the embedded path of the page sent with a 404, `""` for none |

It answers `GET` and `HEAD` with `Content-Type`, `ETag`, `304`, single byte ranges and, when the browser accepts it, the stored gzip
form. A path that isn't embedded is a 404. A file is copied into memory for each answer, and `http`
copies it once more to send it. A text that is stored plain in one piece (up to 8 MiB) skips the first copy.

For a single-page app that routes in the browser:

```blood
bag_http.respond(req, bag_http.Options { fallback: "index.html", not_found: "404.html" })
```

- `/users/7` gets `index.html` with status 200, and the app shows the right page. The redirect to a folder with an index comes first.
- `/app.js` stays a 404 if it isn't embedded: `fallback` never answers a path whose last part has a `.` in it. Nor does it answer a
  path outside `prefix`, or one that isn't UTF-8 or has a NUL in it.
- The fallback page has `cache_control` even with its hash in `v`, since the URL isn't its own.
- Every 404 from `respond` has the page `not_found` as its body, always whole: no `ETag`, `304` or ranges. It has `cache_control`
  too. A bad escape such as `/%zz` never gets to `respond`: `http` answers it with a 400 of its own.
- If `fallback` isn't embedded, the answer is a 404. If `not_found` isn't, the 404 is a plain one.

## `bag_http.url`

```blood
bag_http.url("site.css")?                                                // /site.css?v=<hash>
bag_http.url("img/a b.png", bag_http.Options { prefix: "/static/" })?    // /static/img/a%20b.png?v=<hash>
```

The URL of an embedded file with its hash, for links in pages that your program writes. Give it the options that `respond` gets. It
reads through `bag.Files`, as `respond` does, so in development mode the hash is that of the file on disk. A path that isn't there
fails with `bag.Error.NotFound`.

While `v` is the file's current hash, `respond` answers with `Cache-Control: public, max-age=31536000, immutable`, whatever
`cache_control` says: browsers and proxies keep the file for a year and don't ask again. With any other `v`, or none, the answer has
`cache_control`, so an old URL gets the new file but is never kept for good.

`public` lets a shared cache, such as a CDN, store the file. If only some visitors may see your files, don't put a cache that others
share in front of them, or replace the header of the answer.

## Limits

- **The binary grows** by the size of the files, as stored, and files with the same contents count once. Binary files take a seventh more, since they are stored as text: Blood
  needs far too much memory to compile byte literals.
- **Git must not change line endings** in the generated code, since it holds your files as they are. The
  [`.gitattributes`](#gitattributes) that `gen` writes sees to that. The files you embed are yours to protect: if you use `autocrlf`,
  add a line such as `assets/** -text` to your own `.gitattributes`, or a checkout may change them, and `check` then reports them.
- **Blood files inside an embedded folder** are loaded as your own code. List the folder in `package.blood`:
  `unloaded: ["assets/*"]`.
- **A library that others fetch must not set `"dev": true`.** Give it a [folder](#development-mode-in-a-library) in another member.
- **Compressed files are unpacked at every call**, though only the 1 MiB pieces that the call reads. Keep the result if you need it often.
- **Two files with one name in different case** both work, but a case-insensitive disk can hold only one of them.
- **Tested on Linux (x86_64 and ARM) and macOS 15 (Apple silicon)** with Blood 0.0.28, and nowhere else yet.

What we ran into in Blood itself is in [blood-findings.md](blood-findings.md).
