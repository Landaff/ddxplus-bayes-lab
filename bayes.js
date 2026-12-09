(function (root) {
  "use strict";

  function infer(model, evidence) {
    const scores = model.priors.map(Math.log);
    for (const [column, value] of evidence) {
      // In this star network, each unknown leaf sums to p + (1 - p) = 1.
      // A known leaf instead contributes the CPT entry matching its value.
      for (let disease = 0; disease < scores.length; disease++) {
        const p = model.cpt[disease][column];
        scores[disease] += value === 1 ? Math.log(p) : Math.log1p(-p);
      }
    }
    const maxScore = Math.max(...scores);
    const weights = scores.map(score => Math.exp(score - maxScore));
    const total = weights.reduce((sum, weight) => sum + weight, 0);
    return weights.map((weight, index) => ({ index, probability: weight / total }))
      .sort((a, b) => b.probability - a.probability);
  }

  if (typeof module === "object") module.exports = { infer };
  else root.Bayes = { infer };
})(globalThis);
