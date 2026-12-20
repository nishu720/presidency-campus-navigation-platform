import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Ambulance, HelpCircle, Mail, MapPin, Mic, Phone } from "lucide-react";
import { api } from "../services/api";

export const HelpPage: React.FC = () => {
  const [faqs, setFaqs] = useState<any[]>([]);

  useEffect(() => {
    api.getKnowledge("all").then((r) => setFaqs(r.entries || [])).catch(() => {});
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <div className="pu-navy-grad text-white rounded-2xl p-6 sm:p-8 shadow-lg">
        <h1 className="text-2xl sm:text-3xl font-extrabold">Contact &amp; Campus Help Desk</h1>
        <p className="text-sm text-slate-200 mt-1.5">
          Presidency University, Itgalpur, Rajanukunte, Yelahanka, Bengaluru, Karnataka 560119
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-2">
          <Phone className="w-5 h-5 text-amber-600" />
          <h2 className="font-extrabold text-sm text-[#0c1f3f]">Admissions &amp; Visitor Helpline</h2>
          <p className="text-xs text-slate-600">+91 9022092222 (Mon–Sat, 9:00 AM – 5:30 PM)</p>
          <Link to="/visitor?to=ADM" className="text-xs font-bold text-[#0c1f3f] hover:underline inline-block">
            Navigate to Admission Block →
          </Link>
        </div>

        <div className="bg-red-50 border border-red-200 rounded-2xl p-5 space-y-2">
          <Ambulance className="w-5 h-5 text-red-600" />
          <h2 className="font-extrabold text-sm text-red-900">Medical Room &amp; 24/7 Care</h2>
          <p className="text-xs text-red-800">Manipal Hospitals partnership beside Central Plaza &amp; ATM2.</p>
          <Link to="/visitor?to=MED" className="text-xs font-bold text-red-700 hover:underline inline-block">
            Route to Medical Room →
          </Link>
        </div>

        <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-2">
          <Mail className="w-5 h-5 text-amber-600" />
          <h2 className="font-extrabold text-sm text-[#0c1f3f]">Technical &amp; Navigation Support</h2>
          <p className="text-xs text-slate-600">campusconnect@presidencyuniversity.in</p>
          <p className="text-[11px] text-slate-500 flex items-center gap-1">
            <MapPin className="w-3.5 h-3.5" /> Main Reception: HR Block, Fountain Plaza
          </p>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-2xl p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Mic className="w-5 h-5 text-amber-600" />
          <h2 className="font-extrabold text-base text-[#0c1f3f]">Using the 6-Language Voice Assistant</h2>
        </div>
        <p className="text-xs text-slate-600 leading-relaxed">
          Inside the Navigation Dashboard, select Kannada, English, Hindi, Tamil, Telugu, or Malayalam. Tap the microphone button and speak naturally (e.g., <i>"Take me to D Block"</i> or <i>"ನನ್ನನ್ನು ಡಿ ಬ್ಲಾಕ್‌ಗೆ ಕರೆದುಕೊಂಡು ಹೋಗಿ"</i>). If your browser lacks a local voice pack for a regional language, the platform automatically falls back to backend MP3 voice synthesis and translated text steps.
        </p>
      </div>

      <div className="space-y-3">
        <h2 className="font-extrabold text-lg text-[#0c1f3f] flex items-center gap-2">
          <HelpCircle className="w-5 h-5 text-amber-600" /> Frequently Asked Campus Questions
        </h2>
        <div className="space-y-2.5">
          {faqs.map((f) => (
            <details key={f.id} className="bg-white border border-slate-200 rounded-xl p-4 text-xs">
              <summary className="font-extrabold text-[#0c1f3f] cursor-pointer">{f.title}</summary>
              <p className="mt-2 text-slate-600 leading-relaxed">{f.content_en}</p>
            </details>
          ))}
        </div>
      </div>
    </div>
  );
};
