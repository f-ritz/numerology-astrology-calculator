const fs = require("fs");
const PDFDocument = require("pdfkit");

const animalsData = require("../data/chinese-zodiac.json");
const personalYears = require("../data/personal-years.json");
const compatibility = require("../data/compatibility.json");
const animals = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"];

//
function getChineseAnimal(year) {
  return animals[(year - 4) % 12];
}

//
function reduce(num) {
  while (num > 9) {
    num = String(num)
      .split("")
      .reduce((sum, digit) => sum + Number(digit), 0);
  }

  return num;
}

//
function getPersonalYear(day, month) {
  const currentYear = new Date().getFullYear();

  return reduce(reduce(day) + reduce(month) + reduce(currentYear));
}

function buildReport(day, month, year) {
  const animal = getChineseAnimal(year);

  const personalYear = getPersonalYear(day, month);

  return {
    birthDate: `${day}-${month}-${year}`,

    animal,

    animalInfo: animalsData[animal],

    compatibility: compatibility[animal],

    personalYear,

    personalYearInfo: personalYears[personalYear],
  };
}

function generatePDF(report) {
  const fileName = `reports/${report.birthDate}.pdf`;

  const doc = new PDFDocument({
    margin: 50,
  });

  doc.pipe(fs.createWriteStream(fileName));

  doc.fontSize(15).text("Chinese Astrology Report", {
    align: "center",
  });

  doc.moveDown();

  doc.text(`Date of Birth: ${report.birthDate}`);

  doc.text(`Chinese Zodiac: ${report.animal}`);

  doc.moveDown();

  doc.fontSize(11).text("Personality");

  report.animalInfo.traits.forEach((trait) => {
    doc.text(`• ${trait}`);
  });

  doc.moveDown();

  doc.fontSize(11).text("Strengths");

  report.animalInfo.strengths.forEach((item) => {
    doc.text(`• ${item}`);
  });

  doc.moveDown();

  doc.fontSize(11).text("Challenges");

  report.animalInfo.challenges.forEach((item) => {
    doc.text(`• ${item}`);
  });

  doc.moveDown();

  doc.fontSize(11).text("Personal Year");

  doc.text(`Year ${report.personalYear}`);

  doc.text(report.personalYearInfo.theme);

  doc.moveDown();

  doc.text("Focus On:");

  report.personalYearInfo.focus.forEach((item) => {
    doc.text(`• ${item}`);
  });

  doc.moveDown();

  doc.text("Avoid:");

  report.personalYearInfo.avoid.forEach((item) => {
    doc.text(`• ${item}`);
  });

  doc.moveDown();

  doc.fontSize(11).text("Compatibility");

  doc.text(`Best Matches: ${report.compatibility.best.join(", ")}`);

  doc.text(`Good Matches: ${report.compatibility.good.join(", ")}`);

  doc.text(`Challenging Matches: ${report.compatibility.challenging.join(", ")}`);

  doc.end();

  console.log(`PDF created: ${fileName}`);
}

const dob = process.argv[2];

if (!dob) {
  console.log("Usage: node src/reportEngine.js DD-MM-YYYY");

  process.exit();
}

const [day, month, year] = dob.split("-").map(Number);

const report = buildReport(day, month, year);

generatePDF(report);
