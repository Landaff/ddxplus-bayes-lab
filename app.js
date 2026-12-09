"use strict";
const model = globalThis.DDX_MODEL;
const find = id => document.getElementById(id);
const codes = new Map(model.features.map(({ id }, index) => [id, index]));
const sequence = model.case.steps.map(id => codes.get(id));
const target = model.diseases.findIndex(({ id }) => id === model.case.truth);
const evidence = new Map();
const percent = value => value > .999999 ? ">99.9999%" : value > 0 && value < .000001 ? "<0.0001%" : (100 * value).toFixed(4) + "%";
let step = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function replay(stage) {
  step = stage;
  evidence.clear();
  for (const column of sequence.slice(0, stage)) evidence.set(column, 1);
  find("feature").value = sequence[Math.max(0, stage - 1)];
  render();
}

function render() {
  const ranking = Bayes.infer(model, evidence);
  const states = ["否", "是"];
  find("back").disabled = step === null || step === 0;
  find("next").disabled = step === null || step === sequence.length;
  find("stage").textContent = step === null ? "自定义证据" : `病例回放 ${step} / ${sequence.length}`;
  const selected = Number(find("feature").value);
  find("value").value = evidence.get(selected) ?? "";
  find("observations").replaceChildren(...[...evidence].map(([index, value]) => {
    const { id, label } = model.features[index];
    return element("li", `${id} ${label} — ${states[value]}`);
  }));
  find("count").textContent = `已观测 ${evidence.size} 项，消去 ${model.features.length - evidence.size} 个未知节点。显示前五项。`;
  find("ranking").replaceChildren(...ranking.slice(0, 5).map(({ index, probability }) => {
    const li = element("li");
    const line = element("div", undefined, "line");
    line.append(element("span", model.diseases[index].label), element("span", percent(probability), "prob"));
    const bar = element("progress");
    bar.max = 1;
    bar.value = probability;
    bar.setAttribute("aria-label", model.diseases[index].label);
    li.append(line, bar);
    return li;
  }));
  const rank = ranking.findIndex(({ index }) => index === target);
  find("truth").textContent = `病例标签 GERD · 后验 ${percent(ranking[rank].probability)} · 第 ${rank + 1} 位`;
  find("explanation").textContent = `GERD 先验 ${percent(model.priors[target])}。每项未知证据的两种似然相加为 1。下表保留观测对应的似然。`;
  find("factors").replaceChildren(...[...evidence].map(([index, value]) => {
    const p = model.cpt[target][index];
    const row = element("tr");
    row.append(element("td", model.features[index].id), element("td", states[value]), element("td", percent(value === 1 ? p : 1 - p)));
    return row;
  }));
}

const { count, top1, top3 } = model.metrics;
for (const [label, value] of [
  ["训练病例", model.train.toLocaleString("en-US")], ["测试病例", count.toLocaleString("en-US")],
  ["疾病 / 二元证据", `${model.diseases.length} / ${model.features.length}`],
  ["测试集 Top-1 / Top-3", `${(100 * top1 / count).toFixed(2)}% / ${(100 * top3 / count).toFixed(2)}%`],
]) {
  const item = element("div");
  item.append(element("dt", label), element("dd", value));
  find("metrics").append(item);
}
find("case").textContent = `test.csv 第 ${model.case.line} 行（含表头），标签为胃食管反流病。`;
model.features.forEach(({ id, label }, index) => {
  const option = element("option", `${id} ${label}`);
  option.value = index;
  find("feature").append(option);
});
find("feature").onchange = render;
find("value").onchange = event => {
  const column = Number(find("feature").value);
  const { value } = event.target;
  if (value === "") evidence.delete(column);
  else evidence.set(column, Number(value));
  step = null;
  render();
};
find("back").onclick = () => replay(step - 1);
find("next").onclick = () => replay(step + 1);
find("reset").onclick = () => replay(0);
const initialStage = Number(new URLSearchParams(location.search).get("step"));
replay(Number.isInteger(initialStage) && initialStage >= 0 && initialStage <= sequence.length ? initialStage : 0);
