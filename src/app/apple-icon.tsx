import { ImageResponse } from "next/og";

export const size = {
  width: 180,
  height: 180,
};
export const contentType = "image/png";

export default function AppleIcon() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          borderRadius: 38,
          background: "#f8f7ff",
        }}
      >
        <svg width="144" height="144" viewBox="0 0 512 512">
          <defs>
            <linearGradient id="brand" x1="0" y1="1" x2="1" y2="0">
              <stop offset="0" stopColor="#ff9f1a" />
              <stop offset="0.34" stopColor="#ff3f65" />
              <stop offset="0.68" stopColor="#a52bdf" />
              <stop offset="1" stopColor="#5427ee" />
            </linearGradient>
          </defs>
          <path
            d="M112 68 C145 43 181 42 218 63 L389 166 C427 189 449 219 449 256 C449 294 427 324 389 346 L218 449 C181 471 145 469 112 444 C82 421 69 390 69 351 L69 161 C69 122 82 91 112 68 Z"
            fill="url(#brand)"
          />
          <path
            d="M155 111 C179 94 205 96 232 112 L365 193 C394 211 410 231 410 256 C410 281 394 301 365 319 L232 400 C205 416 179 418 155 401 C132 385 122 362 122 334 L122 178 C122 150 132 127 155 111 Z"
            fill="#f8f7ff"
          />
          <path
            d="M239 171 C239 160 248 151 259 151 H276 C287 151 296 160 296 171 V231 H322 C334 231 340 245 332 254 L277 310 C266 321 249 321 238 310 L183 254 C174 245 181 231 193 231 H239 Z"
            fill="#111d3d"
          />
          <path
            d="M164 285 V319 C164 331 174 341 186 341 H348 C360 341 370 331 370 319 V285"
            fill="none"
            stroke="#111d3d"
            strokeWidth="23"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>
    ),
    { ...size }
  );
}
