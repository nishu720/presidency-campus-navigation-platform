import React from "react";
import { Link } from "react-router-dom";
import { Compass, Mail, MapPin, Phone } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer className="bg-[#091833] text-slate-300 border-t border-white/10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-4 gap-8 text-xs">
        <div className="space-y-3">
          <div className="flex items-center gap-2 text-white font-extrabold text-sm">
            <Compass className="w-5 h-5 text-amber-400" />
            <span>Presidency University – Campus Connect 3D</span>
          </div>
          <p className="text-slate-400 leading-relaxed">
            Intelligent multilingual 2D/3D campus navigation, AI voice assistant, and DSA route optimization platform for Presidency University, Bengaluru.
          </p>
        </div>

        <div>
          <h4 className="text-white font-bold uppercase tracking-wider mb-3">Quick Links</h4>
          <ul className="space-y-2">
            <li><Link to="/visitor" className="hover:text-amber-300 transition">Visitor Navigation (No Login)</Link></li>
            <li><Link to="/explore" className="hover:text-amber-300 transition">Explore 2D &amp; 3D Campus</Link></li>
            <li><Link to="/facilities" className="hover:text-amber-300 transition">Campus Facilities</Link></li>
            <li><Link to="/about" className="hover:text-amber-300 transition">About Project &amp; DSA</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="text-white font-bold uppercase tracking-wider mb-3">Portals</h4>
          <ul className="space-y-2">
            <li><Link to="/login?role=student" className="hover:text-amber-300 transition">Student Login</Link></li>
            <li><Link to="/login?role=faculty" className="hover:text-amber-300 transition">Faculty Login</Link></li>
            <li><Link to="/login?role=admin" className="hover:text-amber-300 transition">Admin Control Centre</Link></li>
            <li><Link to="/help" className="hover:text-amber-300 transition">Help &amp; Emergency Contacts</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="text-white font-bold uppercase tracking-wider mb-3">Campus Contact</h4>
          <ul className="space-y-2 text-slate-400">
            <li className="flex items-start gap-2">
              <MapPin className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
              <span>Itgalpur, Rajanukunte, Yelahanka, Bengaluru, Karnataka 560119</span>
            </li>
            <li className="flex items-center gap-2">
              <Phone className="w-4 h-4 text-amber-400 shrink-0" />
              <span>Admissions &amp; Campus Helpline: +91 9022092222</span>
            </li>
            <li className="flex items-center gap-2">
              <Mail className="w-4 h-4 text-amber-400 shrink-0" />
              <span>campusconnect@presidencyuniversity.in</span>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 py-4 text-center text-[11px] text-slate-400">
        © {new Date().getFullYear()} Presidency University – Campus Connect 3D. Centralized Dijkstra/A* Navigation Engine &amp; 6-Language AI Voice Platform.
      </div>
    </footer>
  );
};
