# Security

## Report a problem

Please report it privately. Open the repository's **Security** tab and choose **Report a vulnerability**. If that isn't there, open
an issue that only asks for a private way to report, without any details of the problem.

Say which version you used, what an attacker could do, and how to reproduce it. Leave out private files.

For problems in the Blood compiler or its standard library, go to [Blood's own repository](https://github.com/anomalyco/blood).

## How it is built

The names and contents of the files you embed may come from anywhere. The design assumes that they are hostile.

- **Files stay data.** `blood-bag gen` writes names and contents so that they can't break out of a literal, a comment or an
  identifier in the generated code. Tests cover this with hostile names and texts.
- **Links can't pull in other files.** A link that would embed something from outside the embedded folder is refused.
- **It writes only into its output folders** and the config that `init` creates. It doesn't write through a link in the output
  path, and never replaces a file there that it didn't make.
- **Few powers.** The `bag` library declares `caps: []`. The command declares only files, environment and standard input and output:
  no network, and no starting of other programs. `bag_http` needs more, because Blood's `http` package does.
- **Development mode reads only known files.** `bag_dev` serves the paths that `gen` found, whatever path is asked for. The
  generated `disk` function fails in a release build. That is what its `dbg` call is for.
- **It uses unaudited cryptography for BLAKE3 only.** Blood's `std.hash` has not been audited. The hashes find changed files,
  let equal files be stored once, and make the ETags and versioned URLs of `bag_http`. They protect no secrets and prove nothing about who made a file.

## What it doesn't do

- **Embedded files are not secret.** Anyone who has your program can read them, and `bag_http` can serve every one of them. Files
  whose name starts with a dot are left out unless you set `"hidden": true`, but nothing else looks for keys or passwords. Run
  `blood-bag list` to see what `gen` would embed.
- **`blood-bag check` is not a signature.** It finds changes and mistakes. Someone who can change your files can also run `gen` again.
- **It doesn't check what is in your files.** Hostile HTML or JavaScript that you embed and serve still runs in the browser.
