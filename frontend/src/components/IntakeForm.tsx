import React, { useState } from "react";

const CITY_DATABASE: Record<string, number> = {
  "北京": 116.4, "上海": 121.47, "广州": 113.26, "深圳": 114.05,
  "成都": 104.06, "杭州": 120.15, "武汉": 114.3, "西安": 108.94,
  "重庆": 106.55, "南京": 118.79, "天津": 117.2, "沈阳": 123.43,
  "哈尔滨": 126.53, "长春": 125.32, "济南": 117.0, "青岛": 120.38,
  "石家庄": 114.51, "郑州": 113.62, "合肥": 117.27, "福州": 119.3,
  "南昌": 115.89, "长沙": 112.93, "南宁": 108.32, "海口": 110.32,
  "昆明": 102.71, "贵阳": 106.63, "兰州": 103.82, "西宁": 101.77,
  "银川": 106.27, "乌鲁木齐": 87.61, "拉萨": 91.11, "台北": 121.56,
  "香港": 114.17, "澳门": 113.54,
};

interface IntakeFormProps {
  onSubmitStart: (name: string, formData: Record<string, unknown>) => void;
}

export const IntakeForm: React.FC<IntakeFormProps> = ({ onSubmitStart }) => {
  const [name, setName] = useState("");
  const [gender, setGender] = useState("male");
  const [year, setYear] = useState("1990");
  const [month, setMonth] = useState("1");
  const [day, setDay] = useState("1");
  const [hour, setHour] = useState("12");
  const [minute, setMinute] = useState("0");
  const [selectedCity, setSelectedCity] = useState("北京");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const resolvedLongitude = CITY_DATABASE[selectedCity] ?? 120.0;
    const displayName = name.trim() || "缘主";

    const payload: Record<string, unknown> = {
      gender,
      longitude: resolvedLongitude,
      name: displayName,
      birthPlace: selectedCity,
      birth_year: parseInt(year),
      birth_month: parseInt(month),
      birth_day: parseInt(day),
      birth_hour: parseInt(hour),
      birth_minute: parseInt(minute),
      selectedCity,
    };

    onSubmitStart(displayName, payload);
  };

  return (
    <div className="min-h-screen bg-parchment flex items-center justify-center p-4 md:p-8 animate-fade-in-up">
      <div className="max-w-xl w-full bg-white rounded-3xl border border-amber-100/80 p-6 md:p-10 space-y-8 shadow-sm relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-1.5 bg-cinnabar" />

        <div className="text-center space-y-3">
          <p className="tracking-[0.5em] text-[10px] text-cinnabar font-serif uppercase font-bold">
            BaZi Engine v1.0
          </p>
          <h2 className="text-3xl font-bold text-slate-900 font-serif tracking-widest">
            乾坤命理推演阁
          </h2>
          <div className="w-12 h-px bg-amber-100 mx-auto my-2" />
          <p className="text-xs text-slate-400 font-sans leading-relaxed">
            融合四家学派投票体系与元认知治理引擎
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6 font-serif text-sm">
          {/* Name + Gender */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <div className="space-y-2">
              <label className="text-xs text-slate-500 tracking-wider">
                姓名
              </label>
              <input
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="缘主"
                className="w-full px-4 py-2.5 border border-amber-100 rounded-xl focus:outline-none focus:ring-2 focus:ring-cinnabar/20 focus:border-cinnabar/40 transition text-slate-800 bg-amber-50/30"
              />
            </div>
            <div className="space-y-2">
              <label className="text-xs text-slate-500 tracking-wider">
                性别
              </label>
              <select
                value={gender}
                onChange={(e) => setGender(e.target.value)}
                className="w-full px-4 py-2.5 border border-amber-100 rounded-xl focus:outline-none focus:ring-2 focus:ring-cinnabar/20 focus:border-cinnabar/40 transition text-slate-800 bg-amber-50/30"
              >
                <option value="male">男</option>
                <option value="female">女</option>
              </select>
            </div>
          </div>

          {/* Birth date */}
          <div className="grid grid-cols-3 gap-3">
            {[
              { label: "年", value: year, setter: setYear, max: 2100 },
              { label: "月", value: month, setter: setMonth, max: 12 },
              { label: "日", value: day, setter: setDay, max: 31 },
            ].map(({ label, value, setter, max }) => (
              <div key={label} className="space-y-2">
                <label className="text-xs text-slate-500 tracking-wider">
                  {label}
                </label>
                <input
                  type="number"
                  value={value}
                  onChange={(e) => setter(e.target.value)}
                  min={1}
                  max={max}
                  className="w-full px-4 py-2.5 border border-amber-100 rounded-xl focus:outline-none focus:ring-2 focus:ring-cinnabar/20 focus:border-cinnabar/40 transition text-slate-800 bg-amber-50/30 text-center"
                />
              </div>
            ))}
          </div>

          {/* Birth time */}
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: "时", value: hour, setter: setHour, max: 23 },
              { label: "分", value: minute, setter: setMinute, max: 59 },
            ].map(({ label, value, setter, max }) => (
              <div key={label} className="space-y-2">
                <label className="text-xs text-slate-500 tracking-wider">
                  {label}
                </label>
                <input
                  type="number"
                  value={value}
                  onChange={(e) => setter(e.target.value)}
                  min={0}
                  max={max}
                  className="w-full px-4 py-2.5 border border-amber-100 rounded-xl focus:outline-none focus:ring-2 focus:ring-cinnabar/20 focus:border-cinnabar/40 transition text-slate-800 bg-amber-50/30 text-center"
                />
              </div>
            ))}
          </div>

          {/* City */}
          <div className="space-y-2">
            <label className="text-xs text-slate-500 tracking-wider">
              出生城市
            </label>
            <select
              value={selectedCity}
              onChange={(e) => setSelectedCity(e.target.value)}
              className="w-full px-4 py-2.5 border border-amber-100 rounded-xl focus:outline-none focus:ring-2 focus:ring-cinnabar/20 focus:border-cinnabar/40 transition text-slate-800 bg-amber-50/30"
            >
              {Object.keys(CITY_DATABASE).map((city) => (
                <option key={city} value={city}>
                  {city}
                </option>
              ))}
            </select>
          </div>

          {/* Submit */}
          <button
            type="submit"
            className="w-full bg-cinnabar text-white font-bold py-3.5 rounded-xl hover:bg-[#7a2218] transition-all shadow-md hover:shadow-lg text-base tracking-widest"
          >
            启动推演
          </button>
        </form>
      </div>
    </div>
  );
};
