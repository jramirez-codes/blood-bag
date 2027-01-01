# blood-bag

A Blood library, and the command that generates code for it, which embed files into a program's binary: what `include_bytes!` and
`rust-embed` do in Rust and `//go:embed` in Go. Blood has nothing built in (anomalyco/blood#1547) and runs no package code during a build, so
`blood-bag` writes ordinary `.blood` source that users commit or generate before `blood build`.

## Layout
- `bag/`: the library users depend on. `caps: []`, no FFI, no dependencies but std. It must stay that small.
- `cli/`: package `blood_bag`, the `blood-bag` command. Caps: Fs, Env, Stdio. Never Net or Process.
- `http/`: package `bag_http`, for serving. `disk/`: package `bag_dev`, for development mode. They are members of their own so that
  nobody pays for them who doesn't use them: Blood asks for the capabilities of every layer in a fetched package, used or not.
- `examples/site/`: its generated code is committed. After a change to the generator, build `blood-bag` and run `gen` there.
- `dev/`: `roundtrip`, `readme` and `example` are tests that CI runs. `measure` gives the table in the README.

## Measured on Blood 0.0.28 (x86_64 Linux)
The limits of literals, the keywords and the findings in `docs/` were checked again on 0.0.30; the costs of `http` and of cloning weren't.
- `const X: [u8; N] = b"..."` works up to 1,048,576 bytes; above that: `invalid_const_expression`. `const X: [u8] = b"abc"` passes `check`; larger ones weren't tried.
- A `.blood` file over 16 MiB is refused. A random byte costs about 2.9 bytes of source, so split over several files well before that.
- `const T: str = r###"..."###` takes megabytes (4 MB built in 0.5 s). It is verbatim: `$`, `{`, `\` need no escape. Pick more `#` than the text holds.
- A function can't return a `[u8]` view of a constant (`view_escapes`), but it can return a `str` constant, pass `X[..]` to a closure, or copy into a `Vec<u8>`.
- A byte literal costs `check` about 450 bytes of memory per byte (8 MiB: 3.7 GB). A `str` costs next to nothing, so binary data is
  stored as text, 7 bits in each character: `literal_pack` in `cli/`, `bag.lend` in `bag/`.
- As byte literals, 1 MB of random bytes: 1.4 s for a release build. 4 MB in four chunks: 3.4 s. The binary grows by the size of the data.
- Many calls to one large `match` whose arms hold a function pointer made `check` take minutes on 0.0.28 (1,000 arms: 12.4 s, and 0.6 s on 0.0.30). Hence one function per file in `names.blood`.
- `dbg` calls `Show` in a development build only. The generated `disk` relies on it to refuse release builds.
- CI also runs on ARM Linux and macOS 15. macOS has no Docker there: `dev/install-macos` installs Blood on the runner and `BLOOD_BAG_NATIVE=1`
  makes `dev/blood` use it. So the `dev/` scripts that CI runs must work with bash 3.2 and BSD tools. APFS refuses file names that aren't UTF-8.
- `dbg` is refused in a fetched package only, not in the other members of its repository. Hence `"dev"` can name a folder in another member.
- A fetched package can only declare namespaces that start with its own name. As a workspace member it can declare any.
- Cloning a `str` constant copies nothing, and `http` sends `Body.Text` like `Body.Bytes`, with one copy into its send buffer. A 4 MB
  text through `respond`: 472 bytes of heap and 1.2 us as `.Text`, 4,000,480 bytes and 0.1 ms as `.Bytes`.
- `std.compress.gzip.decompress` reads joined gzip members. A member of random bytes is a little longer than its input, so a chunk of a
  compressed file can pass 1 MiB: fine for a `str` constant.
- Limits and bugs, with the programs that show them: `docs/blood-findings.md`.
Measure again before relying on anything else, and write what you find here.

## Rules for the code
- Written in Blood. The exceptions are `dev/` and the YAML of CI.
- Pre-alpha language that you weren't trained on: before writing any, read `dev/blood --sh 'cat /opt/blood/share/skill/SKILL.md'`, then
  `references/language.md` and `references/traps.md` beside it, and the topics of `dev/blood guide` you need (packages, testing, effects). Look up
  signatures in `std.sig` and `pkg.sig` there. Never guess an API. `~/Documents/blood-projects/blood-transfuse/src` is working code to learn from: read only.
- Blood and Clang aren't installed on this machine and must not be. `dev/blood` runs them in Docker, pinned to 0.0.30. To raise it: `dev/Dockerfile`, `dev/install-macos`, `workspace.blood` and `package.lock` together.
- Use std before writing helpers: `std.compress`, `std.mime`, `std.hash.blake3`, `std.path`, `std.sys.Fs.write_atomic`. No community packages.
- The same input gives the same output, byte for byte, on every machine: sorted by path, no times, no absolute paths, LF only.
- File names and contents are untrusted: a name or text must never be able to break out of a literal, a comment or an identifier in the generated code.
- Never trap on input. Generated code must pass `blood check` and `blood lint` in the user's project.
- Reach files and output through services, so that tests can use `std.sys.MemFs`. Tests need no network.
- Before a commit, all of these pass: `dev/blood check`, `dev/blood lint`, `dev/blood test`, `dev/blood build blood_bag.main --release -o blood-bag`.
  This machine is shared: at most three Docker runs at a time per agent.

## Never
- Make the repository public, tag a release, or post anywhere but in this repository.
- Write into other repositories.
