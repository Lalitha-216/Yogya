import { useEffect, useState } from "react";
import "./jobs.css";

const COPY = {
  en: {
    title: "Job recommendations",
    intro: "Opportunities matched to the skills saved in your Yogya profile.",
    back: "Back to Skill Passport",
    loading: "Loading job recommendations…",
    loadFailed: "Job recommendations could not be loaded. Please try again.",
    workerNotFound: "No saved worker profile was found for this ID.",
    invalidWorker: "A saved numeric worker ID is required to view job recommendations.",
    retry: "Try again",
    noJobs: "No matching jobs are available right now.",
    demoNotice: "These listings come from Yogya's demo job dataset, not live vacancies.",
    match: "Match",
    employer: "Employer",
    location: "Location",
    jobType: "Job type",
    salaryRange: "Salary range",
    jobId: "Job ID",
    matchedSkills: "Matched required skills",
    missingSkills: "Missing required skills",
    preferredSkills: "Preferred skills",
    noMatchedSkills: "No required skills matched.",
    noMissingSkills: "No missing required skills.",
    noPreferredSkills: "No preferred skills listed.",
    postJob: "Employer demo: post a job",
    postJobNote: "New demo posts are stored locally. Missing worker factors are shown as unavailable, not guessed.",
    titleField: "Job title",
    tradeField: "Trade",
    employerField: "Employer",
    locationField: "Location",
    descriptionField: "Description",
    requiredSkillsField: "Required skills (comma separated)",
    preferredSkillsField: "Preferred skills (comma separated)",
    latitudeField: "Latitude (optional)",
    longitudeField: "Longitude (optional)",
    scheduleField: "Requested schedule",
    daysField: "Days (comma separated, e.g. monday,tuesday)",
    startField: "Start time",
    endField: "End time",
    safetyCriticalField: "Safety-critical job",
    submitJob: "Post job and rank workers",
    posting: "Posting job…",
    postingFailed: "The job could not be posted or workers could not be ranked.",
    posted: "Job posted",
    rankedWorkers: "Ranked workers",
    noWorkers: "No eligible workers found.",
    unavailable: "Unavailable",
    safetyExcluded: "Safety-critical listings were excluded because a completed assessment recorded a safety failure.",
    wageTitle: "Fair-wage guidance",
    wageIntro: "Source-attributed ranges for your trade and area, separate from job listings and match scores.",
    wageLoading: "Loading wage guidance…",
    wageLoadFailed: "Wage guidance could not be loaded.",
    wageNoLocation: "Add a location to your profile to look for area-specific wage guidance.",
    wageUnavailable: "No source-verified wage range is available for this trade and area.",
    wageLow: "Low",
    wageTypical: "Typical",
    wageHigh: "High",
    wageSource: "Source",
    wageReferenceDate: "Reference date",
    wageUnit: "per",
    wageAreaLabel: "Wage reference area / statutory zone",
    wageAreaProfile: "Use profile location (zone not inferred)",
    wageAreaTelangana1: "Telangana Zone I — Municipal Corporations",
    wageAreaTelangana2: "Telangana Zone II — Municipalities",
    wageAreaTelangana3: "Telangana Zone III — Rural and other areas",
    wageAreaAndhra1: "Andhra Pradesh Zone I — Municipal Corporations / Selection or Special Grade Municipalities",
    wageAreaAndhra2: "Andhra Pradesh Zone II — Rest of the state",
    wageEmploymentLabel: "Employment context",
    wageContextUnknown: "Unknown / not confirmed",
    wageContextShops: "Shops and Commercial Establishments",
    wageContextOtherCovered: "Other Code-on-Wages-covered establishment",
    wageContextHousehold: "Household or independent repair work",
    wageSkillLabel: "Skill category",
    wageSkillUnknown: "Unknown / not confirmed",
    wageSkillSkilled: "Skilled",
    wageDesignationConfirm: "I confirm the exact designation matches the cited skilled schedule (required for Telangana).",
    wageScopeNotice: "Statutory references are not typical market wages. Select the exact zone and employment context; city names are not used to infer zones. Household or independent repair work is not assumed to be covered.",
    wageStatutoryLabel: "Statutory minimum reference",
    wageMarketUnavailable: "Typical local market rates have not been independently sourced.",
    wageEffectiveDate: "Effective date",
    wageZone: "Geographic zone",
    wageDisclaimer: "Ranges are indicative, not a guaranteed offer. Confirm the source and local conditions before negotiating.",
    wageSyntheticNotice: "Synthetic demonstration figures — not verified market data. Do not use for wage decisions.",
    selfReported: "Self-reported",
    assessed: "Assessed",
    independentlyVerified: "Independently verified",
    unknownEvidence: "Other evidence",
    trades: { Electrician: "Electrician", Plumber: "Plumber" },
  },
  te: {
    title: "ఉద్యోగ సిఫార్సులు",
    intro: "మీ యోగ్య ప్రొఫైల్‌లో భద్రపరచిన నైపుణ్యాలకు సరిపోయే అవకాశాలు.",
    back: "నైపుణ్య పాస్‌పోర్ట్‌కు తిరిగి వెళ్లండి",
    loading: "ఉద్యోగ సిఫార్సులు లోడ్ అవుతున్నాయి…",
    loadFailed: "ఉద్యోగ సిఫార్సులను లోడ్ చేయలేకపోయాం. మళ్లీ ప్రయత్నించండి.",
    workerNotFound: "ఈ ఐడీకి భద్రపరచిన కార్మికుడి ప్రొఫైల్ కనబడలేదు.",
    invalidWorker: "ఉద్యోగ సిఫార్సుల కోసం భద్రపరచిన సంఖ్యా కార్మిక ఐడీ అవసరం.",
    retry: "మళ్లీ ప్రయత్నించండి",
    noJobs: "ప్రస్తుతం సరిపోయే ఉద్యోగాలు అందుబాటులో లేవు.",
    demoNotice: "ఈ జాబితాలు యోగ్య డెమో ఉద్యోగ డేటా నుంచి వచ్చాయి; ఇవి ప్రత్యక్ష ఖాళీలు కావు.",
    match: "సరిపోలిక",
    employer: "యజమాని",
    location: "ప్రాంతం",
    jobType: "ఉద్యోగ రకం",
    salaryRange: "జీత పరిధి",
    jobId: "ఉద్యోగ ఐడీ",
    matchedSkills: "సరిపోయిన తప్పనిసరి నైపుణ్యాలు",
    missingSkills: "లేని తప్పనిసరి నైపుణ్యాలు",
    preferredSkills: "అభిలషిత నైపుణ్యాలు",
    noMatchedSkills: "తప్పనిసరి నైపుణ్యాలు ఏవీ సరిపోలలేదు.",
    noMissingSkills: "తప్పనిసరి నైపుణ్యాల్లో లోటు లేదు.",
    noPreferredSkills: "అభిలషిత నైపుణ్యాలు పేర్కొనలేదు.",
    postJob: "యజమాని డెమో: ఉద్యోగాన్ని పోస్ట్ చేయండి",
    postJobNote: "కొత్త డెమో ఉద్యోగాలు స్థానికంగా భద్రపరచబడతాయి. లేని కార్మిక వివరాలు ఊహించకుండా అందుబాటులో లేవని చూపిస్తాం.",
    titleField: "ఉద్యోగ శీర్షిక",
    tradeField: "వృత్తి",
    employerField: "యజమాని",
    locationField: "ప్రాంతం",
    descriptionField: "వివరణ",
    requiredSkillsField: "అవసరమైన నైపుణ్యాలు (కామాలతో వేరు చేయండి)",
    preferredSkillsField: "అభిలషిత నైపుణ్యాలు (కామాలతో వేరు చేయండి)",
    latitudeField: "అక్షాంశం (ఐచ్ఛికం)",
    longitudeField: "రేఖాంశం (ఐచ్ఛికం)",
    scheduleField: "అభ్యర్థించిన పని షెడ్యూల్",
    daysField: "రోజులు (కామాలతో, ఉదా. monday,tuesday)",
    startField: "ప్రారంభ సమయం",
    endField: "ముగింపు సమయం",
    safetyCriticalField: "భద్రతకు కీలకమైన పని",
    submitJob: "ఉద్యోగాన్ని పోస్ట్ చేసి కార్మికులను ర్యాంక్ చేయండి",
    posting: "ఉద్యోగం పోస్ట్ అవుతోంది…",
    postingFailed: "ఉద్యోగాన్ని పోస్ట్ చేయడం లేదా కార్మికులను ర్యాంక్ చేయడం సాధ్యం కాలేదు.",
    posted: "ఉద్యోగం పోస్ట్ అయింది",
    rankedWorkers: "ర్యాంక్ చేసిన కార్మికులు",
    noWorkers: "అర్హులైన కార్మికులు కనబడలేదు.",
    unavailable: "అందుబాటులో లేదు",
    safetyExcluded: "పూర్తయిన అంచనాలో భద్రతా వైఫల్యం నమోదైనందున భద్రతకు కీలకమైన ఉద్యోగాలు తొలగించబడ్డాయి.",
    wageTitle: "న్యాయమైన వేతన మార్గదర్శకం",
    wageIntro: "మీ వృత్తి, ప్రాంతానికి మూలాధారాలతో కూడిన పరిధులు; ఇవి ఉద్యోగ జాబితాలు లేదా సరిపోలిక స్కోర్లకు వేరు.",
    wageLoading: "వేతన మార్గదర్శకం లోడ్ అవుతోంది…",
    wageLoadFailed: "వేతన మార్గదర్శకాన్ని లోడ్ చేయలేకపోయాం.",
    wageNoLocation: "ప్రాంతానుసార వేతన మార్గదర్శకం కోసం మీ ప్రొఫైల్‌లో ప్రాంతాన్ని జోడించండి.",
    wageUnavailable: "ఈ వృత్తి, ప్రాంతానికి మూలాధారంతో ధృవీకరించిన వేతన పరిధి లేదు.",
    wageLow: "తక్కువ",
    wageTypical: "సాధారణం",
    wageHigh: "ఎక్కువ",
    wageSource: "మూలం",
    wageReferenceDate: "సూచన తేదీ",
    wageUnit: "ప్రతి",
    wageDisclaimer: "ఈ పరిధులు సూచన మాత్రమే; హామీ ఇచ్చిన ఆఫర్ కాదు. చర్చించే ముందు మూలం, స్థానిక పరిస్థితులను నిర్ధారించండి.",
    wageSyntheticNotice: "సింథటిక్ ప్రదర్శన గణాంకాలు — మార్కెట్ డేటాగా ధృవీకరించబడలేదు. వేతన నిర్ణయాలకు ఉపయోగించవద్దు.",
    selfReported: "స్వయంగా తెలిపినవి",
    assessed: "అంచనా వేయబడినవి",
    independentlyVerified: "స్వతంత్రంగా ధృవీకరించినవి",
    unknownEvidence: "ఇతర ఆధారం",
    trades: { Electrician: "ఎలక్ట్రీషియన్", Plumber: "ప్లంబర్" },
  },
  hi: {
    title: "नौकरी सुझाव",
    intro: "आपकी योग्या प्रोफ़ाइल में दर्ज कौशलों से मेल खाते अवसर।",
    back: "कौशल पासपोर्ट पर वापस जाएँ",
    loading: "नौकरी सुझाव लोड हो रहे हैं…",
    loadFailed: "नौकरी सुझाव लोड नहीं हो सके। कृपया फिर कोशिश करें।",
    workerNotFound: "इस आईडी के लिए कामगार की सहेजी हुई प्रोफ़ाइल नहीं मिली।",
    invalidWorker: "नौकरी सुझाव देखने के लिए सहेजी हुई संख्यात्मक कामगार आईडी ज़रूरी है।",
    retry: "फिर कोशिश करें",
    noJobs: "अभी कोई मेल खाती नौकरी उपलब्ध नहीं है।",
    demoNotice: "ये सूचियाँ योग्या के डेमो जॉब डेटा से हैं, लाइव रिक्तियाँ नहीं।",
    match: "मेल",
    employer: "नियोक्ता",
    location: "स्थान",
    jobType: "काम का प्रकार",
    salaryRange: "वेतन सीमा",
    jobId: "जॉब आईडी",
    matchedSkills: "मेल खाते ज़रूरी कौशल",
    missingSkills: "नहीं मिले ज़रूरी कौशल",
    preferredSkills: "वांछित कौशल",
    noMatchedSkills: "कोई ज़रूरी कौशल मेल नहीं खाया।",
    noMissingSkills: "कोई ज़रूरी कौशल बाकी नहीं है।",
    noPreferredSkills: "कोई वांछित कौशल सूचीबद्ध नहीं है।",
    postJob: "नियोक्ता डेमो: नौकरी पोस्ट करें",
    postJobNote: "नई डेमो नौकरियाँ स्थानीय रूप से सहेजी जाती हैं। कामगार की अनुपलब्ध जानकारी का अनुमान नहीं लगाया जाएगा।",
    titleField: "नौकरी का शीर्षक",
    tradeField: "काम का प्रकार",
    employerField: "नियोक्ता",
    locationField: "स्थान",
    descriptionField: "विवरण",
    requiredSkillsField: "ज़रूरी कौशल (कॉमा से अलग करें)",
    preferredSkillsField: "वांछित कौशल (कॉमा से अलग करें)",
    latitudeField: "अक्षांश (वैकल्पिक)",
    longitudeField: "देशांतर (वैकल्पिक)",
    scheduleField: "अनुरोधित काम का समय",
    daysField: "दिन (कॉमा से, जैसे monday,tuesday)",
    startField: "शुरू होने का समय",
    endField: "समाप्ति का समय",
    safetyCriticalField: "सुरक्षा-महत्वपूर्ण काम",
    submitJob: "नौकरी पोस्ट करें और कामगारों को रैंक करें",
    posting: "नौकरी पोस्ट हो रही है…",
    postingFailed: "नौकरी पोस्ट नहीं हो सकी या कामगारों की रैंकिंग नहीं हो सकी।",
    posted: "नौकरी पोस्ट की गई",
    rankedWorkers: "रैंक किए गए कामगार",
    noWorkers: "कोई योग्य कामगार नहीं मिला।",
    unavailable: "उपलब्ध नहीं",
    safetyExcluded: "पूरी हुई जाँच में सुरक्षा-संबंधी विफलता दर्ज होने के कारण सुरक्षा-महत्वपूर्ण नौकरियाँ हटाई गईं।",
    wageTitle: "उचित वेतन मार्गदर्शन",
    wageIntro: "आपके काम और क्षेत्र के स्रोत-आधारित दायरे; ये नौकरी सूची और मैच स्कोर से अलग हैं।",
    wageLoading: "वेतन मार्गदर्शन लोड हो रहा है…",
    wageLoadFailed: "वेतन मार्गदर्शन लोड नहीं हो सका।",
    wageNoLocation: "क्षेत्र-विशिष्ट वेतन मार्गदर्शन देखने के लिए अपनी प्रोफ़ाइल में स्थान जोड़ें।",
    wageUnavailable: "इस काम और क्षेत्र के लिए स्रोत से सत्यापित वेतन सीमा उपलब्ध नहीं है।",
    wageLow: "कम",
    wageTypical: "सामान्य",
    wageHigh: "अधिक",
    wageSource: "स्रोत",
    wageReferenceDate: "संदर्भ तिथि",
    wageUnit: "प्रति",
    wageDisclaimer: "ये संकेतात्मक सीमाएँ हैं, पक्का प्रस्ताव नहीं। बातचीत से पहले स्रोत और स्थानीय स्थितियों की पुष्टि करें।",
    wageSyntheticNotice: "सिंथेटिक प्रदर्शन आँकड़े — सत्यापित बाज़ार डेटा नहीं। वेतन निर्णयों के लिए उपयोग न करें।",
    selfReported: "स्वयं बताए गए",
    assessed: "आकलित",
    independentlyVerified: "स्वतंत्र रूप से सत्यापित",
    unknownEvidence: "अन्य साक्ष्य",
    trades: { Electrician: "इलेक्ट्रीशियन", Plumber: "प्लंबर" },
  },
};

const isRecord = (value) =>
  value !== null && typeof value === "object" && !Array.isArray(value);

function evidenceLabel(level, t) {
  if (level === "SELF_REPORTED") return t.selfReported;
  if (level === "ASSESSED") return t.assessed;
  if (level === "INDEPENDENTLY_VERIFIED") return t.independentlyVerified;
  return level || t.unknownEvidence;
}

function formatWage(value, currency, language) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "—";
  const locale = language === "te" ? "te-IN" : language === "hi" ? "hi-IN" : "en-IN";
  return `${currency} ${value.toLocaleString(locale)}`;
}

function JobSkills({ title, skills, emptyText, t, showEvidence = false }) {
  return (
    <section className="job-skill-section">
      <h3>{title}</h3>
      {skills.length ? (
        <ul className="job-skill-list">
          {skills.map((skill, index) => {
            const name = typeof skill === "string" ? skill : skill?.skill_name;
            if (!name) return null;
            return (
              <li key={`${name}-${index}`}>
                <span>{name}</span>
                {showEvidence && skill.evidence_level && (
                  <small>{evidenceLabel(skill.evidence_level, t)}</small>
                )}
              </li>
            );
          })}
        </ul>
      ) : (
        <p className="job-muted">{emptyText}</p>
      )}
    </section>
  );
}

export default function JobRecommendationsPage({
  apiBase,
  language,
  workerId,
  onBack,
}) {
  const t = { ...COPY.en, ...(COPY[language] || {}) };
  const [attempt, setAttempt] = useState(0);
  const [request, setRequest] = useState(null);
  const [posting, setPosting] = useState(false);
  const [postingError, setPostingError] = useState("");
  const [postedJob, setPostedJob] = useState(null);
  const [rankedWorkers, setRankedWorkers] = useState([]);
  const [workerRankingLoaded, setWorkerRankingLoaded] = useState(false);
  const [wageSelection, setWageSelection] = useState(null);
  const [wageRequest, setWageRequest] = useState({
    key: "",
    status: "idle",
    guidance: null,
  });
  const requestKey = `${apiBase}:${workerId}:${attempt}`;
  const currentWageSelection = wageSelection?.key === requestKey
    ? wageSelection
    : {
        key: requestKey,
        area: "",
        employmentContext: "unknown",
        skillCategory: "unknown",
        designationConfirmed: false,
      };
  const updateWageSelection = (changes) =>
    setWageSelection({ ...currentWageSelection, ...changes });
  const invalidWorker = !Number.isInteger(workerId) || workerId <= 0;
  const requestIsCurrent = request?.key === requestKey;
  const requestStatus = invalidWorker
    ? "error"
    : requestIsCurrent
      ? request.status
      : "loading";
  const requestError = invalidWorker
    ? "invalidWorker"
    : requestIsCurrent
      ? request.error
      : null;
  const data = requestStatus === "success" ? request.data : null;
  const jobs = Array.isArray(data?.jobs) ? data.jobs.filter(isRecord) : [];
  const trade = t.trades[data?.trade] || data?.trade;
  const workerLocation = typeof data?.worker_location === "string"
    ? data.worker_location.trim()
    : "";
  const wageArea = currentWageSelection.area || workerLocation;
  const wageRequestKey = [
    requestKey,
    data?.trade || "",
    wageArea,
    currentWageSelection.employmentContext,
    currentWageSelection.skillCategory,
    currentWageSelection.designationConfirmed,
  ].join(":");
  const wageStatus = requestStatus !== "success"
    ? "idle"
    : !workerLocation
      ? "no-location"
      : wageRequest.key === wageRequestKey
        ? wageRequest.status
        : "loading";
  const wageGuidance = wageRequest.key === wageRequestKey
    ? wageRequest.guidance
    : null;

  async function submitJob(event) {
    event.preventDefault();
    const formElement = event.currentTarget;
    setPosting(true);
    setPostingError("");
    setPostedJob(null);
    setRankedWorkers([]);
    setWorkerRankingLoaded(false);
    const formData = new FormData(event.currentTarget);
    const days = String(formData.get("schedule_days") || "")
      .split(",")
      .map((day) => day.trim().toLowerCase())
      .filter(Boolean);
    const start = String(formData.get("schedule_start") || "");
    const end = String(formData.get("schedule_end") || "");
    if (days.length && (!start || !end)) {
      setPostingError(t.postingFailed);
      setPosting(false);
      return;
    }

    const numberOrNull = (name) => {
      const value = String(formData.get(name) || "").trim();
      return value ? Number(value) : null;
    };
    const skillsFrom = (name) =>
      String(formData.get(name) || "")
        .split(",")
        .map((skill) => skill.trim())
        .filter(Boolean);
    const payload = {
      job_title: formData.get("job_title"),
      trade: formData.get("trade"),
      employer_name: formData.get("employer_name"),
      location: formData.get("location"),
      description: formData.get("description"),
      required_skills: skillsFrom("required_skills"),
      preferred_skills: skillsFrom("preferred_skills"),
      salary_min: numberOrNull("salary_min"),
      salary_max: numberOrNull("salary_max"),
      job_type: formData.get("job_type") || "Full-time",
      latitude: numberOrNull("latitude"),
      longitude: numberOrNull("longitude"),
      schedule: days.map((day) => ({ day, start, end })),
      safety_critical: formData.get("safety_critical") === "on",
    };

    try {
      const base = apiBase.replace(/\/$/, "");
      const response = await fetch(`${base}/api/jobs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const created = await response.json();
      if (!response.ok || !isRecord(created.job)) {
        throw new Error(created.detail || t.postingFailed);
      }
      setPostedJob(created.job);

      const rankingResponse = await fetch(
        `${base}/api/jobs/${encodeURIComponent(created.job.job_id)}/workers`
      );
      const ranking = await rankingResponse.json();
      if (!rankingResponse.ok || !Array.isArray(ranking.workers)) {
        throw new Error(ranking.detail || t.postingFailed);
      }
      setRankedWorkers(ranking.workers);
      setWorkerRankingLoaded(true);
      formElement.reset();
    } catch (error) {
      setPostingError(error.message || t.postingFailed);
    } finally {
      setPosting(false);
    }
  }

  useEffect(() => {
    let active = true;
    const controller = new AbortController();

    if (invalidWorker) {
      return () => {
        active = false;
        controller.abort();
      };
    }

    const base = apiBase.replace(/\/$/, "");
    async function loadRecommendations() {
      try {
        const response = await fetch(
          `${base}/api/workers/${workerId}/jobs`,
          { signal: controller.signal }
        );
        if (!response.ok) {
          const error = new Error("Job recommendations request failed");
          error.status = response.status;
          throw error;
        }

        const payload = await response.json();
        if (
          !isRecord(payload) ||
          payload.worker_id !== workerId ||
          typeof payload.trade !== "string" ||
          !Array.isArray(payload.jobs)
        ) {
          throw new Error("Job recommendations response has an invalid shape");
        }
        if (active) {
          setRequest({ key: requestKey, status: "success", data: payload });
        }
      } catch (error) {
        if (!active || error.name === "AbortError") return;
        setRequest({
          key: requestKey,
          status: "error",
          error: error.status === 404 ? "workerNotFound" : "loadFailed",
        });
      }
    }

    loadRecommendations();
    return () => {
      active = false;
      controller.abort();
    };
  }, [apiBase, invalidWorker, requestKey, workerId]);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    if (requestStatus !== "success" || typeof data?.trade !== "string") {
      return undefined;
    }
    if (!workerLocation) return undefined;
    const base = apiBase.replace(/\/$/, "");
    const params = new URLSearchParams({
      trade: data.trade,
      location: wageArea,
      employment_context: currentWageSelection.employmentContext,
      skill_category: currentWageSelection.skillCategory,
      designation_confirmed: String(currentWageSelection.designationConfirmed),
    });
    async function loadWageGuidance() {
      try {
        const response = await fetch(
          `${base}/api/wages/guidance?${params.toString()}`,
          { signal: controller.signal }
        );
        const payload = await response.json();
        if (
          !response.ok ||
          !isRecord(payload) ||
          !["available", "unavailable"].includes(payload.status)
        ) {
          throw new Error("Wage guidance request failed");
        }
        if (active) {
          setWageRequest({
            key: wageRequestKey,
            status: "loaded",
            guidance: payload,
          });
        }
      } catch (error) {
        if (!active || error.name === "AbortError") return;
        setWageRequest({
          key: wageRequestKey,
          status: "error",
          guidance: null,
        });
      }
    }
    loadWageGuidance();
    return () => {
      active = false;
      controller.abort();
    };
  }, [
    apiBase,
    data?.trade,
    requestStatus,
    wageArea,
    currentWageSelection.employmentContext,
    currentWageSelection.skillCategory,
    currentWageSelection.designationConfirmed,
    wageRequestKey,
    workerLocation,
  ]);

  return (
    <section className="jobs-page" aria-labelledby="jobs-title" lang={language}>
      <button type="button" className="back-link jobs-back" onClick={onBack}>
        ← {t.back}
      </button>

      <header className="jobs-heading">
        <span className="section-kicker">YOGYA · {t.title}</span>
        <h1 id="jobs-title">{t.title}</h1>
        <p>{t.intro}</p>
        {trade && <span className="jobs-trade">{trade}</span>}
      </header>

      <details className="job-posting-panel">
        <summary>{t.postJob}</summary>
        <p>{t.postJobNote}</p>
        <form className="job-posting-form" onSubmit={submitJob}>
          <label>
            {t.titleField}
            <input name="job_title" required maxLength={160} />
          </label>
          <label>
            {t.tradeField}
            <select name="trade" required defaultValue="Electrician">
              <option value="Electrician">{t.trades.Electrician}</option>
              <option value="Plumber">{t.trades.Plumber}</option>
            </select>
          </label>
          <label>
            {t.employerField}
            <input name="employer_name" required maxLength={160} />
          </label>
          <label>
            {t.locationField}
            <input name="location" required maxLength={160} />
          </label>
          <label className="job-posting-wide">
            {t.descriptionField}
            <textarea name="description" required maxLength={2000} rows={3} />
          </label>
          <label className="job-posting-wide">
            {t.requiredSkillsField}
            <input name="required_skills" required />
          </label>
          <label className="job-posting-wide">
            {t.preferredSkillsField}
            <input name="preferred_skills" />
          </label>
          <label>
            {t.latitudeField}
            <input name="latitude" type="number" min="-90" max="90" step="any" />
          </label>
          <label>
            {t.longitudeField}
            <input name="longitude" type="number" min="-180" max="180" step="any" />
          </label>
          <fieldset className="job-posting-wide">
            <legend>{t.scheduleField}</legend>
            <label>
              {t.daysField}
              <input name="schedule_days" placeholder="monday,tuesday" />
            </label>
            <div className="job-posting-times">
              <label>{t.startField}<input name="schedule_start" type="time" /></label>
              <label>{t.endField}<input name="schedule_end" type="time" /></label>
            </div>
          </fieldset>
          <label className="job-posting-check">
            <input name="safety_critical" type="checkbox" defaultChecked />
            {t.safetyCriticalField}
          </label>
          <div className="job-posting-wide">
            <button type="submit" disabled={posting}>
              {posting ? t.posting : t.submitJob}
            </button>
            {postingError && <p role="alert">{postingError}</p>}
          </div>
        </form>
        {postedJob && (
          <section className="job-posted-results" aria-live="polite">
            <h3>{t.posted}: {postedJob.job_title}</h3>
            <h4>{t.rankedWorkers}</h4>
            {workerRankingLoaded && rankedWorkers.length === 0 ? (
              <p>{t.noWorkers}</p>
            ) : (
              <ol>
                {rankedWorkers.map((worker) => (
                  <li key={worker.worker_id}>
                    <strong>#{worker.worker_id} — {worker.match_percentage}%</strong>
                    <p>{worker.explanation}</p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        )}
      </details>

      {requestStatus === "loading" && (
        <div className="status-message jobs-status" role="status" aria-live="polite">
          <span className="loading-spinner" />
          {t.loading}
        </div>
      )}

      {requestStatus === "error" && (
        <div className="status-message warning-message jobs-status" role="alert">
          <p>{t[requestError] || t.loadFailed}</p>
          {requestError !== "invalidWorker" && (
            <button
              type="button"
              className="jobs-retry"
              onClick={() => setAttempt((value) => value + 1)}
            >
              {t.retry}
            </button>
          )}
        </div>
      )}

      {requestStatus === "success" && (
        <>
          {data.demo === true && (
            <div className="jobs-demo-notice" role="note">{t.demoNotice}</div>
          )}
          {data.safety_critical_exclusion === true && (
            <div className="jobs-demo-notice" role="alert">{t.safetyExcluded}</div>
          )}
          <section className="wage-guidance" aria-labelledby="wage-guidance-title">
            <h2 id="wage-guidance-title">{t.wageTitle}</h2>
            <p className="job-muted">{t.wageIntro}</p>
            <p className="wage-scope-notice" role="note">{t.wageScopeNotice}</p>
            {workerLocation && (
              <div className="wage-context-fields">
                <label>
                  {t.wageAreaLabel}
                  <select
                    value={currentWageSelection.area}
                    onChange={(event) =>
                      updateWageSelection({ area: event.target.value })
                    }
                  >
                    <option value="">{`${t.wageAreaProfile}: ${workerLocation}`}</option>
                    <optgroup label="Telangana">
                      <option value="Telangana Zone I">{t.wageAreaTelangana1}</option>
                      <option value="Telangana Zone II">{t.wageAreaTelangana2}</option>
                      <option value="Telangana Zone III">{t.wageAreaTelangana3}</option>
                    </optgroup>
                    <optgroup label="Andhra Pradesh">
                      <option value="Andhra Pradesh Zone I">{t.wageAreaAndhra1}</option>
                      <option value="Andhra Pradesh Zone II">{t.wageAreaAndhra2}</option>
                    </optgroup>
                  </select>
                </label>
                <label>
                  {t.wageEmploymentLabel}
                  <select
                    value={currentWageSelection.employmentContext}
                    onChange={(event) =>
                      updateWageSelection({
                        employmentContext: event.target.value,
                      })
                    }
                  >
                    <option value="unknown">{t.wageContextUnknown}</option>
                    <option value="shops_commercial_establishment">{t.wageContextShops}</option>
                    <option value="other_code_covered_establishment">{t.wageContextOtherCovered}</option>
                    <option value="household_or_independent">{t.wageContextHousehold}</option>
                  </select>
                </label>
                <label>
                  {t.wageSkillLabel}
                  <select
                    value={currentWageSelection.skillCategory}
                    onChange={(event) =>
                      updateWageSelection({ skillCategory: event.target.value })
                    }
                  >
                    <option value="unknown">{t.wageSkillUnknown}</option>
                    <option value="skilled">{t.wageSkillSkilled}</option>
                  </select>
                </label>
                {wageArea.startsWith("Telangana") && (
                  <label className="wage-designation-check">
                    <input
                      type="checkbox"
                      checked={currentWageSelection.designationConfirmed}
                      onChange={(event) =>
                        updateWageSelection({
                          designationConfirmed: event.target.checked,
                        })
                      }
                    />
                    {t.wageDesignationConfirm}
                  </label>
                )}
              </div>
            )}
            {wageStatus === "loading" && (
              <p role="status">{t.wageLoading}</p>
            )}
            {wageStatus === "error" && (
              <p role="alert">{t.wageLoadFailed}</p>
            )}
            {wageStatus === "no-location" && (
              <p role="status">{t.wageNoLocation}</p>
            )}
            {wageStatus === "loaded" &&
              wageGuidance?.status === "unavailable" && (
                <>
                  <p role="status">
                    {wageGuidance.message || t.wageUnavailable}
                  </p>
                  {wageGuidance.reference_status === "expired" &&
                    wageGuidance.source_url && (
                      <p className="wage-provenance">
                        {t.wageSource}:{" "}
                        <a
                          href={wageGuidance.source_url}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {wageGuidance.source_name}
                        </a>{" "}
                        · {t.wageReferenceDate}: {wageGuidance.notification_date}
                        {" · "}{t.wageEffectiveDate}: {wageGuidance.effective_date}
                        {" · "}Valid through: {wageGuidance.valid_until}
                      </p>
                    )}
                </>
              )}
            {wageStatus === "loaded" &&
              wageGuidance?.status === "available" && (
                <>
                  {wageGuidance.is_synthetic === true && (
                    <p className="wage-synthetic-notice" role="alert">
                      {t.wageSyntheticNotice}
                    </p>
                  )}
                  {wageGuidance.wage_type === "statutory_minimum" ? (
                    <>
                      <dl className="wage-values wage-values-statutory">
                        <div>
                          <dt>{t.wageStatutoryLabel}</dt>
                          <dd>
                            {formatWage(
                              wageGuidance.statutory_minimum,
                              wageGuidance.currency,
                              language
                            )}{" "}
                            {t.wageUnit} {wageGuidance.unit}
                          </dd>
                        </div>
                      </dl>
                      <p className="wage-scope-notice">{wageGuidance.rate_basis}</p>
                      <p className="wage-scope-notice">
                        {wageGuidance.geographic_zone} — {wageGuidance.zone_definition}
                      </p>
                      <p className="wage-scope-notice">{wageGuidance.applicability_note}</p>
                      {wageGuidance.vda_note && (
                        <p className="wage-scope-notice">{wageGuidance.vda_note}</p>
                      )}
                      <p className="job-muted">{wageGuidance.market_rate_message}</p>
                    </>
                  ) : (
                    <dl className="wage-values">
                      {[
                        [t.wageLow, wageGuidance.low],
                        [t.wageTypical, wageGuidance.typical],
                        [t.wageHigh, wageGuidance.high],
                      ].map(([label, value]) => (
                        <div key={label}>
                          <dt>{label}</dt>
                          <dd>
                            {formatWage(value, wageGuidance.currency, language)}
                          </dd>
                        </div>
                      ))}
                    </dl>
                  )}
                  <p className="wage-provenance">
                    {wageGuidance.currency} {t.wageUnit}{" "}
                    {wageGuidance.unit}
                    {wageGuidance.geographic_zone &&
                      ` · ${t.wageZone}: ${wageGuidance.geographic_zone}`}
                    {" · "}{t.wageSource}:{" "}
                    <a
                      href={wageGuidance.source_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {wageGuidance.source_name}
                    </a>{" "}
                    · {t.wageReferenceDate}: {wageGuidance.notification_date || wageGuidance.reference_date}
                    {wageGuidance.effective_date &&
                      ` · ${t.wageEffectiveDate}: ${wageGuidance.effective_date}`}
                  </p>
                  {wageGuidance.wage_type !== "statutory_minimum" && (
                    <p className="job-muted">{t.wageDisclaimer}</p>
                  )}
                </>
              )}
          </section>
          {jobs.length ? (
            <div className="jobs-list">
              {jobs.map((job) => (
                <article className="job-card" key={job.job_id}>
                  <header className="job-card-header">
                    <div>
                      <span className="job-id">{t.jobId}: {job.job_id}</span>
                      <h2>{job.job_title}</h2>
                      <p>{job.employer_name}</p>
                    </div>
                    <div className="job-match">
                      <strong>
                        {typeof job.match_percentage === "number"
                          ? `${job.match_percentage}%`
                          : "—"}
                      </strong>
                      <span>{t.match}</span>
                    </div>
                  </header>

                  {job.explanation && (
                    <p className="job-ranking-explanation">{job.explanation}</p>
                  )}
                  {isRecord(job.component_scores) && (
                    <div className="job-component-scores">
                      {Object.entries(job.component_scores).map(([name, score]) => (
                        <span key={name}>
                          {name}: {typeof score === "number" ? `${score}%` : t.unavailable}
                        </span>
                      ))}
                    </div>
                  )}

                  {job.description && (
                    <p className="job-description">{job.description}</p>
                  )}

                  <div className="job-details">
                    <div><span>{t.location}</span><strong>{job.location || "—"}</strong></div>
                    <div><span>{t.jobType}</span><strong>{job.job_type || "—"}</strong></div>
                    <div>
                      <span>{t.salaryRange}</span>
                      <strong>
                        {job.salary_min ?? "—"} – {job.salary_max ?? "—"}
                      </strong>
                    </div>
                  </div>

                  <div className="job-skills-grid">
                    <JobSkills
                      title={t.matchedSkills}
                      skills={Array.isArray(job.matched_skills) ? job.matched_skills : []}
                      emptyText={t.noMatchedSkills}
                      t={t}
                      showEvidence
                    />
                    <JobSkills
                      title={t.missingSkills}
                      skills={Array.isArray(job.missing_skills) ? job.missing_skills : []}
                      emptyText={t.noMissingSkills}
                      t={t}
                    />
                    <JobSkills
                      title={t.preferredSkills}
                      skills={Array.isArray(job.preferred_skills) ? job.preferred_skills : []}
                      emptyText={t.noPreferredSkills}
                      t={t}
                    />
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="jobs-empty">
              <h2>{t.noJobs}</h2>
            </div>
          )}
        </>
      )}

      <div className="jobs-page-actions">
        <button type="button" className="as-button-secondary" onClick={onBack}>
          ← {t.back}
        </button>
      </div>
    </section>
  );
}
