const fs = require("fs");
const PDFDocument = require("pdfkit");

const astrologyEngine = require("./astro.js");

// PDF HELPERS

function addPageTitle(doc, text) {
  doc.font("Helvetica-Bold").fontSize(28).fillColor("#030407").text(text, {
    align: "center",
  });

  doc.moveDown(2);
}

function addHeader(doc, text) {
  doc.moveDown();

  doc.font("Helvetica-Bold").fontSize(20).fillColor("#3f65bc").text(text);

  doc.moveDown(0.5);
}

function addSubHeader(doc, text) {
  doc.moveDown(0.5);

  doc.font("Helvetica-Bold").fontSize(14).fillColor("#4add76").text(text);

  doc.moveDown(0.25);
}

function addParagraph(doc, text) {
  doc.font("Helvetica").fontSize(11).fillColor("black").text(text, {
    align: "justify",
  });

  doc.moveDown(0.5);
}

function addBullets(doc, items) {
  if (!items) return;

  items.forEach((item) => {
    doc.font("Helvetica").fontSize(11).text(`• ${item}`);
  });

  doc.moveDown();
}

function addSeparator(doc) {
  doc.moveDown();

  doc.strokeColor("#cbd5e1").lineWidth(1).moveTo(50, doc.y).lineTo(550, doc.y).stroke();

  doc.moveDown();
}

function addInfoRow(doc, label, value) {
  doc.font("Helvetica-Bold").text(`${label}: `, {
    continued: true,
  });

  doc.font("Helvetica").text(value);
}

// PDF GENERATOR

function generateReport(dob) {
  const [day, month, year] = dob.split("-").map(Number);

  const report = astrologyEngine.calculate(day, month, year);

  const fileName = `reports/${dob}.pdf`;

  const doc = new PDFDocument({
    size: "A4",
    margin: 50,
  });

  doc.pipe(fs.createWriteStream(fileName));

  //COVER PAGE
  addPageTitle(doc, "Chinese Astrology Report");

  doc.font("Helvetica").fontSize(16).text(report.birthDate, {
    align: "center",
  });

  doc.moveDown(2);

  doc.font("Helvetica-Bold").fontSize(18).text(report.traditional.animal, {
    align: "center",
  });

  doc.font("Helvetica").fontSize(12).text(report.traditional.element, {
    align: "center",
  });

  // TABLE OF CONTENTS
  doc.addPage();

  addHeader(doc, "Table of Contents");

  [
    "Personal Information",
    "Traditional Chinese Astrology",
    "Personality Traits",
    "Strengths",
    "Challenges",
    "Compatibility",
    "Personal Year",
    "GG33 Archetype",
    "Trine Analysis",
    "Opposite Sign",
    "Summary",
  ].forEach((section) => {
    doc.text(section);
  });

  // PERSONAL INFO
  doc.addPage();

  addHeader(doc, "Personal Information");

  addInfoRow(doc, "Date of Birth", report.birthDate);

  addInfoRow(doc, "Chinese Zodiac", report.traditional.animal);

  addInfoRow(doc, "Element", report.traditional.element);

  addInfoRow(doc, "Personal Year", String(report.traditional.personalYear));

  addSeparator(doc);

  // TRADITIONAL ASTROLOGY
  addHeader(doc, "Traditional Chinese Astrology");

  addSubHeader(doc, "Personality Traits");

  addBullets(doc, report.traditional.animalInfo.traits);

  addSubHeader(doc, "Strengths");

  addBullets(doc, report.traditional.animalInfo.strengths);

  addSubHeader(doc, "Challenges");

  addBullets(doc, report.traditional.animalInfo.challenges);

  // ELEMENT
  doc.addPage();

  addHeader(doc, "Element Influence");

  addParagraph(doc, `Your element is ${report.traditional.element}.`);

  addSubHeader(doc, "Keywords");

  addBullets(doc, report.traditional.elementInfo.keywords);

  addSubHeader(doc, "Strengths");

  addBullets(doc, report.traditional.elementInfo.strengths);

  addSubHeader(doc, "Potential Challenges");

  addBullets(doc, report.traditional.elementInfo.challenges);

  // Compatibility
  doc.addPage();

  addHeader(doc, "Compatibility");

  addInfoRow(doc, "Best Matches", report.traditional.compatibility.best.join(", "));

  addInfoRow(doc, "Good Matches", report.traditional.compatibility.good.join(", "));

  addInfoRow(doc, "Challenging Matches", report.traditional.compatibility.challenging.join(", "));

  // PERSONAL YEAR
  doc.addPage();

  addHeader(doc, "Personal Year Forecast");

  addInfoRow(doc, "Year", String(report.traditional.personalYear));

  addInfoRow(doc, "Theme", report.traditional.personalYearInfo.theme);

  addSubHeader(doc, "Focus On");

  addBullets(doc, report.traditional.personalYearInfo.focus);

  addSubHeader(doc, "Avoid");

  addBullets(doc, report.traditional.personalYearInfo.avoid);

  // GG33 SECTION
  doc.addPage();

  addHeader(doc, "GG33 Archetype Analysis");

  addInfoRow(doc, "Archetype", report.gg33.archetype.archetype);

  addSubHeader(doc, "Keywords");

  addBullets(doc, report.gg33.archetype.keywords);

  // TRINE
  addHeader(doc, "Trine Analysis");

  addInfoRow(doc, "Group", report.gg33.trine.name);

  addSubHeader(doc, "Shared Traits");

  addBullets(doc, report.gg33.trine.sharedTraits);

  // OPPOSITE SIGN
  addHeader(doc, "Opposite Sign");

  addInfoRow(doc, "Opposite", report.gg33.opposite);

  addParagraph(
    doc,
    `${report.traditional.animal} and ${report.gg33.opposite} often represent contrasting approaches to life, offering opportunities for balance and growth.`,
  );

  // SUMMARY
  doc.addPage();

  addHeader(doc, "Summary");

  addParagraph(
    doc,
    `This report combines traditional Chinese astrology interpretations with archetype-based zodiac analysis. Your core sign is ${report.traditional.animal}, influenced by the ${report.traditional.element} element and shaped by the themes of Personal Year ${report.traditional.personalYear}.`,
  );

  addParagraph(
    doc,
    `Your GG33-style archetype is ${report.gg33.archetype.archetype}, connected to the ${report.gg33.trine.name} trine and balanced through interaction with the ${report.gg33.opposite} sign.`,
  );

  doc.end();

  console.log(`Report generated: ${fileName}`);
}

// CLI
const dob = process.argv[2];

if (!dob) {
  console.log("Usage: node src/reportGenerator.js DD-MM-YYYY");
  process.exit();
}

generateReport(dob);
