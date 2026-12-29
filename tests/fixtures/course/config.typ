// Course metadata shim.
//
// The canonical values live in `config.toml`. This file loads the TOML and
// re-exports each field so Typst documents can do `#import "../config.typ": ...`.
//
// Edit `config.toml`, not this file.

#let _cfg = toml("config.toml")

#let course-code      = _cfg.at("course-code")
#let course-name      = _cfg.at("course-name")
#let textbook-author  = _cfg.at("textbook-author")
#let textbook-title   = _cfg.at("textbook-title")
#let textbook-edition = _cfg.at("textbook-edition")
#let companion-book   = _cfg.at("companion-book", default: "")
#let instructor       = _cfg.at("instructor")
#let institution      = _cfg.at("institution")
#let term             = _cfg.at("term", default: "")
#let zulip-stream     = _cfg.at("zulip-stream", default: "")
#let site-url         = _cfg.at("site-url", default: "")
#let cryo-voice-url   = _cfg.at("cryo-voice-url", default: "")

#let _short = _cfg.at("textbook-short", default: "")
#let textbook-short = if _short == "" { textbook-author } else { _short }
