// Match whole words, including Hindi vowel marks. More specific foods come first.
const foods = [
  ["🫗", "oil oils tel तेल"],
  ["🥥", "coconut nariyal नारियल"],
  ["🫑", "capsicum shimla शिमला"],
  ["🌶️", "chilli chillies chili chilies mirch mirchi मिर्च मिर्ची"],
  ["🧅", "onion onions pyaaz pyaz pyaaj pyaj piyaz प्याज प्याज़ कांदा"],
  ["🍅", "tomato tomatoes tamatar tamaatar टमाटर"],
  ["🥔", "potato potatoes aloo alu आलू"],
  ["🧄", "garlic lehsun lahsun lasun लहसुन"],
  ["🫚", "ginger adrak अदरक"],
  ["🥕", "carrot carrots gajar गाजर"],
  ["🥬", "spinach palak पालक"], ["🥬", "cabbage"], ["🥬", "lettuce"],
  ["🥬", "cauliflower gobhi gobi गोभी फूलगोभी"],
  ["🥦", "broccoli ब्रोकली"],
  ["🥒", "cucumber cucumbers kheera khira खीरा"],
  ["🍆", "aubergine eggplant brinjal baingan बैंगन"],
  ["🫛", "peas pea matar मटर"],
  ["🌽", "corn makka bhutta मक्का भुट्टा"],
  ["🍄", "mushroom mushrooms मशरूम"],
  ["🍋", "lemon lemons lime nimbu नींबू नीम्बू"],
  ["🌿", "coriander cilantro dhaniya dhania mint pudina basil parsley धनिया पुदीना"],
  ["🧂", "salt namak नमक"],
  ["🍚", "rice chawal चावल"],
  ["🫘", "beans lentils dal daal rajma chana chickpeas दाल राजमा चना"],
  ["🌾", "flour wheat atta maida besan आटा मैदा बेसन"],
  ["🫓", "roti chapati naan paratha रोटी नान पराठा"],
  ["🍞", "bread ब्रेड"],
  ["🥚", "egg eggs anda ande अंडा अंडे"],
  ["🧀", "paneer cheese पनीर चीज़"],
  ["🧈", "butter ghee makhan मक्खन घी"],
  ["🥛", "milk doodh dudh दूध"],
  ["🥣", "curd yogurt yoghurt dahi दही"],
  ["🍗", "chicken murgh चिकन मुर्गा"],
  ["🥩", "mutton meat keema मटन कीमा"],
  ["🐟", "fish machli machhli मछली"],
  ["🍤", "shrimp prawn prawns झींगा"],
  ["🍵", "tea chai patti चाय पत्ती"],
  ["☕", "coffee कॉफी"],
  ["💧", "water pani paani पानी"],
  ["🍯", "honey shahad शहद"],
  ["🥜", "peanut peanuts groundnuts moongfali मूंगफली"],
  ["🍌", "banana bananas kela केला"],
  ["🥭", "mango mangoes aam आम"],
  ["🍎", "apple apples seb सेब"],
  ["🍫", "chocolate cocoa चॉकलेट"],
  ["🥄", "sugar chini cheeni shakkar चीनी शक्कर"], ["🥄", "cumin jeera जीरा"],
  ["🥄", "turmeric haldi हल्दी"], ["🥄", "masala मसाला"], ["🥄", "asafoetida hing हींग"],
  ["🥄", "cardamom elaichi इलायची"], ["🥄", "cinnamon dalchini दालचीनी"],
  ["🥣", "oats oatmeal"], ["🥄", "pepper kali काली"],
].map(([emoji, names]) => [emoji, names.normalize().split(" ")]);

const wordsOf = text => new Set(text.normalize().toLowerCase().split(/[^\p{L}\p{M}]+/u));

// A model can confidently repeat a misheard word or add a plausible substitute.
// Ask about unfamiliar foods and foods without a matching mention in the recording.
export function namesToReview(ingredients, transcript) {
  const spoken = wordsOf(transcript);
  return ingredients.filter(item => {
    if (item.optional) return false;
    const words = wordsOf(item.name);
    const groups = foods.filter(([, names]) => names.some(name => words.has(name)));
    return !groups.length || groups.some(([, names]) => !names.some(name => spoken.has(name)));
  }).map(item => item.name);
}

export function ingredientEmoji(name) {
  if (/\p{Extended_Pictographic}/u.test(name)) return "";
  const text = name.normalize().toLowerCase();
  if (/\bbell peppers?\b/.test(text)) return "🫑";
  const words = new Set(text.split(/[^\p{L}\p{M}]+/u));
  return foods.find(([, names]) => names.some(word => words.has(word)))?.[0] ?? "";
}
