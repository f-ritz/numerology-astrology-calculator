const animals = ["Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig"];
const elements = ["Wood", "Fire", "Earth", "Metal", "Water"];

// in maker
function getChineseAnimal(year) {
  return animals[(year - 4) % 12];
}

function getChineseElement(year) {
  const index = Math.floor(((year - 4) % 10) / 2);
  return elements[index];
}

// in maker
function reduceNumber(num) {
  while (num > 9) {
    num = String(num)
      .split("")
      .reduce((sum, digit) => sum + Number(digit), 0);
  }

  return num;
}

// in maker
function getPersonalYear(day, month) {
  const currentYear = new Date().getFullYear();

  const universalYear = reduceNumber(currentYear);

  return reduceNumber(reduceNumber(day) + reduceNumber(month) + universalYear);
}

module.exports = {
  getChineseAnimal,
  getChineseElement,
  getPersonalYear,
};
