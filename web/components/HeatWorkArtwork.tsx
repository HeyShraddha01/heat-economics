import Image from "next/image";

export default function HeatWorkArtwork() {
  return (
    <div className="masthead-art-frame">
      <Image
        src="/images/india-heat-work-editorial.jpg"
        alt="Editorial gouache and block-print illustration of two Indian women workers in handloom sarees harvesting golden crops under a radiating terracotta sun, with rural rooftops and power lines on the horizon"
        width={1200}
        height={900}
        priority
        className="masthead-art-img"
      />
    </div>
  );
}
