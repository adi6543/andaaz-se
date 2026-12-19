const isTea = text => /चाय|चाए|चाई|\b(chai|tea)\b/i.test(text);
// Common recognition errors from Hindi voice notes. Never change the recording
// or transcript unless the cook accepts the displayed suggestion.
export function reviewTranscript(text) {
  if (/\b(?:chammach|doodh|garam|daalo|karein|paani)\b/i.test(text)) {
    text = text
      .replace(/\bdood\b/gi, "doodh")
      .replace(/\bchotaa?\s+chammach\b/gi, "chhota chammach")
      .replace(/\bchammach,\s+(?=cheeni\b|haldi\b|namak\b|chai\b)/gi, "chammach ")
      .replace(/\bminitt?\s+tak\b/gi, "minute tak")
      .replace(/\bdeemee\s+aach\b/gi, "dheemi aanch")
      .replace(/\bgaram paro se\b/gi, "garam parosein");
  }
  if (!isTea(text)) return text;
  return text
    .replace(/आज\s+आम\s+(?=(?:आदरग|अदरग|अदरक)\s+वाली)/g, "आज हम ")
    .replace(/आदरग|अदरग/g, "अदरक")
    .replace(/चाए|चाई/g, "चाय")
    .replace(/छोडी\s+अदरक/g, "थोड़ी अदरक")
    .replace(/इच्व्मच\s+आपती/g, "एक चम्मच चाय पत्ती")
    .replace(/चम्वच|चमबच/g, "चम्मच")
    .replace(/चाय\s+पती/g, "चाय पत्ती")
    .replace(/कप\s+दूडालो/g, "कप दूध डालो")
    .replace(/(?:पाज|पाच)\s+मिन(?:ट्ट|िप|ट)/g, "पाँच मिनट")
    .replace(/मिनट\s+कुबालो/g, "मिनट तक उबालो")
    .replace(/विच्चाय\s+चन्नी से चार/g, "फिर चाय छन्नी से छानकर")
    .replace(/गरम गरम पर वसो/g, "गरम गरम परोसो");
}
