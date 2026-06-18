const zodiacData = require("../data/chinese-zodiac.json");

const personalYearData = require("../data/personal-years.json");

const { getChineseAnimal, getChineseElement, getPersonalYear } = require("./zodiacCalculator");

function generateReport(day, month, year) {
  const animal = getChineseAnimal(year);

  const element = getChineseElement(year);

  const personalYear = getPersonalYear(day, month);

  return {
    birthDate: `${day}-${month}-${year}`,

    animal,
    element,

    zodiac: zodiacData[animal],

    personalYear,

    personalYearInfo: personalYearData[personalYear],
  };
}

module.exports = generateReport;
