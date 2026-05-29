import React from "react";

interface PrintCoverPageProps {
  userName: string;
  fourPillars: string;
  strength: string;
  date: string;
}

export const PrintCoverPage: React.FC<PrintCoverPageProps> = ({
  userName,
  fourPillars,
  strength,
  date,
}) => {
  return (
    <div
      id="pdf-page-cover"
      className="hidden print:block w-full h-screen bg-parchment flex flex-col items-center justify-center p-12"
    >
      <div className="text-center space-y-8">
        <div className="text-6xl opacity-30">&#9775;</div>
        <h1 className="text-4xl font-serif font-bold text-slate-900 tracking-[0.3em]">
          命理推演报告
        </h1>
        <div className="w-24 h-px bg-cinnabar mx-auto" />
        <div className="space-y-2 text-sm text-slate-600 font-serif">
          <p>缘主: {userName}</p>
          <p>四柱: {fourPillars}</p>
          {strength && <p>身: {strength}</p>}
          <p>生成日期: {date}</p>
        </div>
        <div className="text-[10px] text-slate-300 mt-12">
          BaZi Engine v1.0 | 四家学派投票 + 元认知治理
        </div>
      </div>
    </div>
  );
};
