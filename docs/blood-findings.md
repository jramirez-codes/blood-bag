# What we ran into in Blood

Limits and bugs of Blood that shaped blood-bag, each with the smallest program that shows it. All were seen on Blood 0.0.28,
x86_64 Linux, in the container of `dev/blood`. On 0.0.30 they are still there, except where an entry says otherwise. None has been reported to the Blood project.

## A byte literal takes hundreds of times its size in memory to compile

```blood
namespace m

// 1,048,576 random bytes, as `\xHH` or printable ASCII. Eight of these, each in its own file.
const B0: [u8; 1048576] = b"\x89\x00..."
```

- **Expected:** memory in proportion to the source, as for `const T: str = r#"..."#`: 290 MB for 8 MiB of text.
- **Happened:** `blood check` peaks at 1.9 GB for 4 MiB of random bytes and at 3.7 GB for 8 MiB, so about 450 bytes for each. A
  literal inside a function costs the same. A project with 32.5 MB of mixed files needed 8 GB or more, and was killed on a CI machine.
- **In blood-bag:** binary data is stored as text, 7 bits in each character, and unpacked a chunk at a time. That project now peaks
  at 1.1 GB. Binary files take a seventh more room in the program.

## `blood check` slows down steeply when many calls reach one big `match` with function pointers

```blood
namespace slow

pub enum Body {
    Text(str)
    Chunks { visit: fn(u64) -> u64 }
}

pub struct File {
    pub path: str
    pub body: Body
}

priv fn visit(i: u64) -> u64 { i }

fn pick(i: u64) -> File {
    match i {
        0 => at(0)
        // ... one arm for each number
        _ => at(999)
    }
}

priv fn at(i: u64) -> File {
    match i {
        0 => File { path: "f0", body: .Chunks { visit: visit } }
        // ... one arm for each number
        _ => File { path: "f999", body: .Chunks { visit: visit } }
    }
}
```

- **Expected:** time that grows with the number of arms, as it does when every arm holds `.Text("x")` instead: 0.1 s for 1,000
  arms and 0.2 s for 2,000.
- **Happened:** 2.6 s for 500 arms, and not finished after 12 s for 1,000.
- **Fixed by 0.0.30:** 0.2 s for 500 arms and 0.6 s for 1,000, where 0.0.28 took 1.7 s and 12.4 s in the same test.
- **In blood-bag:** every file has a function of its own that builds its `File`, and `at` only calls those. 5,000 files are
  checked in 0.8 s.

## A package must allow everything that `http` may do

```blood
Package {
    name: "bag_http"
    caps: []
    deps: [Dep { name: "http", source: .Blood }]
}
```

- **Expected:** a package that only builds `http.Response` values can say `caps: []`.
- **Happened:** `dependency 'http' requires capability '.Clock', which exceeds package 'bag_http' own caps ceiling`. The same goes
  for `Fs`, `Net`, `Process`, `Random` and `Scheduler`.
- **In blood-bag:** `bag_http` lists them all, though its own code uses none. `bag` doesn't depend on it and keeps `caps: []`.

## `std.json.decode` accepts unknown keys

```blood
namespace app

@derive(std.Json)
struct Conf {
    folder: str
    hidden: bool = false
}

test "a misspelled key" {
    assert (try std.json.decode<Conf>("{\"folder\": \"a\", \"hiden\": true}")).is_err()
}
```

- **Expected:** a way to have unknown keys refused, since a misspelled setting would otherwise do nothing, silently.
- **Happened:** it decodes, and no attribute for it was found in `std.sig`.
- **In blood-bag:** the config is read with `std.json.Cursor`, key by key.

## No documented way to tell a release build from a development build

- **Expected:** a constant or a function in `std`.
- **Happened:** nothing in `std.sig` or the guides. `dbg` does tell them apart: a release build strips it and doesn't call the
  value's `Show`.
- **In blood-bag:** the generated `disk` function uses that, so that development mode can't start in a release build. If a later
  Blood changes what `dbg` does, it has to change too.

## A layer that needs `Fs` can only be tested with the capability, even on files in memory

```blood
// package.blood: Package { name: "app", caps: [] }
namespace app

pub service Notes { fn read() -> str; }

pub layer Disk: Notes needs { std.sys.Fs } {
    fn read() -> str { std.sys.Fs.read_text("note") ?? "" }
}

test "no real file is touched" {
    provide { std.sys.MemFs, Disk } { assert Notes.read() == "" }
}
```

- **Expected:** it runs, since `std.sys.MemFs` reaches nothing outside the program.
- **Happened:** `service_wiring`: "cannot provide `app.Disk`: package does not declare capability `.Fs`".
- **In blood-bag:** the layer is in a package of its own, `bag_dev`, that declares `.Fs`. The next entry is the reason.

## A fetched package needs a capability for a layer that nobody uses

```blood
// The package `notes`, with caps: [], fetched with `blood pkg add file:///path/to/notes`
namespace notes

pub fn one() -> u64 { 1 }

pub service Notes { fn read() -> str; }

pub layer Disk: Notes needs { std.sys.Fs } {
    fn read() -> str { std.sys.Fs.read_text("note") ?? "" }
}
```

- **Expected:** a program that only calls `notes.one()` checks. The layer takes `Fs` from whoever provides it, and the guide says
  that `caps` doesn't block what a caller passes in `needs`.
- **Happened:** `service_wiring`: "`notes.Disk` needs `std.sys.Fs` (`.Fs`), which its external package was not granted". The same
  code as a member of one workspace checks, so it only shows once the package is fetched.
- **In blood-bag:** development mode is `bag_dev`, a package of its own. `bag` has no layer that needs anything.

## Not pinned down: `UseUninit` for a value whose field is assigned in branches

- **Seen in:** a draft of `respond_file` in `http/respond.blood`. It made `let res = http.Response.empty(status)`, assigned `res.body`
  in the branches of an `if`, one of them with a call that can fail (`.Bytes(file.range(from, to)?)`), and then called
  `res = helper(move res, ..)`.
- **Expected:** it checks.
- **Happened:** `[lower] unsupported ownership: BIR ownership rule UseUninit`.
- **No small program shows it yet:** the attempts to reduce it all passed. Not tried again on 0.0.30.
- **In blood-bag:** the body is chosen first with `let body = if ..`, and the response is built from it at once.

## A fetched package may not contain `dbg`, and only `check` always says so

```blood
namespace noisy

pub fn one() -> u64 {
    dbg("here")
    1
}
```

- **Expected:** either the package is refused by every command, or `dbg` is ignored in it, as in a release build.
- **Happened:** fetched from Git, `blood check` refuses the project with `dbg_in_external`. `blood build` and `blood run` refuse it
  too when the project calls `one`, but not when nothing calls it.
- **In blood-bag:** the generated `disk` function needs `dbg`. For a library that others fetch, `"dev"` names a folder in another
  member of the workspace, and `disk` goes there. Only the fetched package is searched for `dbg`, not the other members of its
  repository: `check`, `build` and `run` pass, whether the library is in a folder of its own or in the root.
