document$.subscribe(({ body }) => { 
  const mathElements = body.querySelectorAll('.arithmatex');
  if (mathElements.length === 0) return;

  renderMathInElement(body, {
    delimiters: [
      { left: "$$",  right: "$$",  display: true },
      { left: "$",   right: "$",   display: false },
      { left: "\\(", right: "\\)", display: false },
      { left: "\\[", right: "\\]", display: true }
    ],
  });
});
