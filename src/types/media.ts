export type Platform =
  | "youtube"
  | "facebook"
  | "instagram"
  | "tiktok"
  | "twitter"
  | "reddit"
  | "pinterest";

export type ContentType =
  | "video"
  | "shorts"
  | "reel"
  | "post"
  | "audio"
  | "image"
  | "carousel"
  | "album"
  | "profile"
  | "profile_picture"
  | "cover_photo";

export type ConversionType = "original" | "mp4" | "mp3" | "zip";

export type JobStatus =
  | "queued"
  | "validating"
  | "downloading"
  | "processing"
  | "ready"
  | "failed"
  | "expired";

export interface MediaFormat {
  format_id: string;
  ext: string;
  label: string;
  resolution: string | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  vcodec: string | null;
  acodec: string | null;
  abr_kbps: number | null;
  vbr_kbps: number | null;
  tbr_kbps: number | null;
  filesize_bytes: number | null;
  filesize_approx: boolean;
  has_video: boolean;
  has_audio: boolean;
  requires_merge: boolean;
  media_kind: "video" | "audio" | "image";
}

export interface ResolutionOption {
  resolution: string;
  height: number;
  fps: number | null;
  best_format_id: string;
  filesize_bytes: number | null;
  filesize_approx: boolean;
  ext: string;
  requires_merge: boolean;
}

export interface AudioOption {
  format_id: string;
  label: string;
  ext: string;
  conversion: ConversionType;
  abr_kbps: number | null;
  acodec: string | null;
  filesize_bytes: number | null;
  filesize_approx: boolean;
}

export interface ThumbnailInfo {
  url: string | null;
  token: string | null;
  width: number | null;
  height: number | null;
}

export interface ImageAsset {
  index: number;
  media_id: string | null;
  url: string;
  preview_url: string | null;
  preview_token: string | null;
  filename: string;
  ext: string;
  mime_type: string | null;
  width: number | null;
  height: number | null;
  filesize_bytes: number | null;
  is_profile_picture: boolean;
  is_cover_photo: boolean;
  resolution_note: string | null;
}

export interface ProfileInfo {
  username: string | null;
  display_name: string | null;
  profile_url: string;
  avatar: ImageAsset | null;
  cover_photo: ImageAsset | null;
  resolution_note: string | null;
}

export interface CarouselItem {
  index: number;
  media_id: string | null;
  title: string;
  content_type: ContentType;
  duration_seconds: number | null;
  thumbnail: ThumbnailInfo | null;
  formats: MediaFormat[];
  resolutions: ResolutionOption[];
  audio_options: AudioOption[];
  available_conversions: ConversionType[];
  is_image_only: boolean;
}

export interface InspectResponse {
  platform: Platform;
  content_type: ContentType;
  source_url: string;
  media_id: string | null;
  title: string;
  uploader: string | null;
  duration_seconds: number | null;
  thumbnail: ThumbnailInfo | null;
  resolutions: ResolutionOption[];
  formats: MediaFormat[];
  audio_options: AudioOption[];
  available_conversions: ConversionType[];
  is_image_only: boolean;
  is_carousel?: boolean;
  media_items?: CarouselItem[];
  image_count?: number;
  images?: ImageAsset[];
  profile?: ProfileInfo | null;
  caption?: string | null;
  supports_zip?: boolean;
  watermark_free?: boolean | null;
  warnings: string[];
}

export interface DownloadCreatedResponse {
  job_id: string;
  status: JobStatus;
  platform: Platform;
  conversion: ConversionType;
  status_url: string;
  message: string;
}

export interface JobStatusResponse {
  job_id: string;
  status: JobStatus;
  platform: Platform | null;
  conversion: ConversionType;
  progress: number;
  message: string;
  title: string | null;
  filename: string | null;
  mime_type: string | null;
  file_size_bytes: number | null;
  download_token: string | null;
  download_url: string | null;
  expires_at: string | null;
  error: string | null;
  error_code: string | null;
  created_at: string;
  updated_at: string;
}
