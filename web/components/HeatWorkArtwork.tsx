export default function HeatWorkArtwork() {
  return (
    <svg className="heat-work-art" viewBox="0 0 600 380" aria-hidden="true">
      <defs>
        <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#fff7e6" />
          <stop offset="1" stopColor="#d8ece0" />
        </linearGradient>
        <radialGradient id="sun" cx="50%" cy="50%" r="50%">
          <stop offset="0" stopColor="#ffc76e" />
          <stop offset="1" stopColor="#f07879" />
        </radialGradient>
        <linearGradient id="cloth" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#168e86" />
          <stop offset="1" stopColor="#203c60" />
        </linearGradient>
        <pattern id="field-lines" width="25" height="18" patternUnits="userSpaceOnUse" patternTransform="rotate(-12)">
          <path d="M0 8 Q12 2 25 8" fill="none" stroke="#167e79" strokeOpacity=".2" strokeWidth="1.5" />
        </pattern>
        <clipPath id="art-window"><path d="M23 183C41 79 170 18 296 42c120-42 258 24 278 127 20 103-54 174-155 185H150C63 347 8 279 23 183Z" /></clipPath>
      </defs>
      <g clipPath="url(#art-window)">
        <path fill="url(#paper)" d="M0 0h600v380H0z" />
        <circle cx="431" cy="101" r="69" fill="#f7e7cc" opacity=".62" />
        <circle cx="431" cy="101" r="48" fill="url(#sun)" />
        <path className="art-heat-wave wave-one" d="M343 82c25-15 44 14 69 0s43 14 68 0" />
        <path className="art-heat-wave wave-two" d="M331 105c25-15 44 14 69 0s43 14 68 0" />
        <path className="art-heat-wave wave-three" d="M350 129c25-15 44 14 69 0s43 14 68 0" />
        <path fill="#a9c7a2" d="M0 264c84-35 135-20 211 5s142 31 222-4 128-35 167-22v137H0Z" />
        <path fill="#6d9b91" d="M0 295c91-24 155 4 232 19s153 1 218-23 114-26 150-10v99H0Z" />
        <path fill="url(#field-lines)" d="M0 250h600v130H0z" />
        <path fill="#263f5b" d="M0 335c91-28 167-10 247 3s154 4 219-13 104-22 134-14v69H0Z" />
        <g fill="none" stroke="#287d76" strokeWidth="5" strokeLinecap="round" opacity=".68">
          <path d="M71 264c-7-34 2-54 20-73m-8 46c-17-9-25-22-26-36m33 18c16-9 21-21 23-35" />
          <path d="M521 270c-6-31 2-49 17-68m-7 42c-14-8-21-19-22-32m29 15c13-8 18-18 20-29" />
        </g>
        <g>
          <path fill="#243149" d="M245 170c-1-28 15-47 39-48 23 0 39 19 36 48-2 19-16 32-38 32-22 0-36-12-37-32Z" />
          <path fill="#e9697c" d="M252 150c4-28 22-43 43-38 17 4 27 15 30 33-16-8-33-9-48-4-8 3-16 7-25 9Z" />
          <path fill="#d97871" d="M267 180c14 11 29 11 43 0l18 21c-7 20-8 38-5 58l-58 12c8-28 6-49-4-72Z" />
          <path fill="url(#cloth)" d="M265 195c-18 19-31 52-37 93l-22 67h100c-3-27 6-49 25-72l29-36-32-44-27 40-23-19Z" />
          <path fill="#225c69" d="M274 206c19 15 38 23 57 20l14 22c-16 22-25 49-27 80l-33-5c9-36 5-72-11-117Z" />
          <path fill="#b86d50" d="M254 205c-8 17-11 36-9 56l-24 3c-8-22-8-43 2-63Z" />
          <path fill="#b86d50" d="M333 216c18 4 32 0 43-12l13 17c-10 18-25 27-46 26Z" />
          <path fill="#203c60" d="M376 196c24-8 48-7 71 3l-8 45c-24 7-48 7-72 0Z" />
          <path fill="#efa24f" d="M375 201h69l-4 9h-64Z" />
          <path fill="none" stroke="#f4d4a9" strokeWidth="3" opacity=".75" d="M276 226c17 13 31 18 47 16m-44 14c12 7 24 11 35 12" />
          <path fill="#68423e" d="M237 351h25l-5 22h-35Zm45 0h25l8 22h-34Z" />
        </g>
        <path fill="none" stroke="#fff0d8" strokeWidth="2" opacity=".45" d="M27 292c108-24 167 6 248 23s160 2 302-37" />
      </g>
    </svg>
  );
}
