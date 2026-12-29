#import "../config.typ": course-code, course-name, instructor

#let learning-sheet-template(
  week: 1,
  title: "Topic",
  readings: none,
  terms: (),
  abstract: none,
  body,
) = {
  set page(paper: "a4")
  set text(font: ("Libertinus Serif", "Noto Serif CJK SC"), size: 10pt)
  [*#course-code · #course-name — Week #week: #title* (#instructor)]
  if abstract != none { par(abstract) }
  body
}
