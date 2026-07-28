import Image from "next/image";

function AvatarImage({ src, alt, size = 40 }: { src: string; alt: string; size?: number }) {
  return (
    <div
      className="overflow-hidden rounded-full"
      style={{ width: size, height: size }}
    >
      <Image
        src={src}
        alt={alt}
        width={size}
        height={size}
        className="object-cover"
      />
    </div>
  );
}

function AvatarInitials({ name, size = 40 }: { name: string; size?: number }) {
  const initial = name.charAt(0).toUpperCase();
  return (
    <div
      className="flex items-center justify-center rounded-full bg-zinc-200 text-sm font-medium text-zinc-600 dark:bg-zinc-800 dark:text-zinc-300"
      style={{ width: size, height: size }}
    >
      {initial}
    </div>
  );
}

export { AvatarImage, AvatarInitials };