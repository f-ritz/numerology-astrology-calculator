// Getting all needed data.
const animalsData = require("../data/chinese-zodiac.json");
const elementsData = require("../data/elements.json");
const compatibilityData = require("../data/compatibility.json");
const personalYearsData = require("../data/personal-years.json");
const gg33Data = require("../data/gg33-style-zodiac.json");
const animals = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"];
const elements = ["Wood", "Fire", "Earth", "Metal", "Water"];

function getAnimal(year) {
  return animals[(year - 4) % 12];
}

function getElement(year) {
  const index = Math.floor(((year - 4) % 10) / 2);

  return elements[index];
}

function reduce(number) {
  while (number > 9) {
    number = String(number)
      .split("")
      .reduce((a, b) => a + Number(b), 0);
  }

  return number;
}

function getPersonalYear(day, month) {
  const currentYear = new Date().getFullYear();

  return reduce(reduce(day) + reduce(month) + reduce(currentYear));
}

function findTrine(animal) {
  const trines = gg33Data.trines;

  for (const key in trines) {
    if (trines[key].animals.includes(animal)) {
      return trines[key];
    }
  }

  return null;
}

function calculate(day, month, year) {
  const animal = getAnimal(year);

  const element = getElement(year);

  const personalYear = getPersonalYear(day, month);

  return {
    birthDate: `${day}-${month}-${year}`,

    traditional: {
      animal,
      element,

      animalInfo: animalsData[animal],

      elementInfo: elementsData[element],

      compatibility: compatibilityData[animal],

      personalYear,

      personalYearInfo: personalYearsData[personalYear],
    },

    gg33: {
      animal,

      archetype: gg33Data.animals[animal],

      trine: findTrine(animal),

      opposite: gg33Data.opposites[animal],
    },
  };
}

module.exports = {
  calculate,
};
