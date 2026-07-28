import { AvatarImage, AvatarInitials } from "./Avatar";
interface UserCardProps {
  name: string;
  avatarUrl?: string | null;
}

export default function UserCard({ name, avatarUrl }: UserCardProps) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-950">
      {avatarUrl ? (
        <AvatarImage src={avatarUrl} alt={name} size={40} />
      ) : (
        <AvatarInitials name={name} size={40} />
      )}
      <span className="text-sm font-medium text-zinc-900 dark:text-zinc-100">
        {name}
      </span>
    </div>
  );
}