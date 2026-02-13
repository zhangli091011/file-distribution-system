#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
用户管理工具

用于添加用户并设置权限的命令行工具
"""

import sys
import asyncio
import getpass
from pathlib import Path

# 添加 server 目录到路径
sys.path.insert(0, str(Path(__file__).parent / "server"))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / "server" / ".env")

from app.database import async_session_maker, init_db
from app.models.user import User
from app.utils.hash import hash_password
from sqlalchemy import select


class UserManager:
    """用户管理器"""
    
    @staticmethod
    async def list_users():
        """列出所有用户"""
        async with async_session_maker() as db:
            result = await db.execute(select(User))
            users = result.scalars().all()
            
            if not users:
                print("\n暂无用户")
                return
            
            print("\n" + "="*70)
            print(f"{'用户名':<20} {'角色':<15} {'创建时间':<25}")
            print("="*70)
            
            for user in users:
                role_name = "管理员" if user.role == "admin" else "普通用户"
                created_at = user.created_at.strftime("%Y-%m-%d %H:%M:%S")
                print(f"{user.username:<20} {role_name:<15} {created_at:<25}")
            
            print("="*70)
    
    @staticmethod
    async def add_user(username: str, password: str, role: str = "user"):
        """
        添加用户
        
        Args:
            username: 用户名
            password: 密码
            role: 角色 (admin/user)
        """
        async with async_session_maker() as db:
            # 检查用户是否已存在
            result = await db.execute(
                select(User).where(User.username == username)
            )
            existing_user = result.scalar_one_or_none()
            
            if existing_user:
                print(f"\n❌ 用户 '{username}' 已存在")
                return False
            
            # 创建新用户
            new_user = User(
                username=username,
                password_hash=hash_password(password),
                role=role
            )
            
            db.add(new_user)
            await db.commit()
            
            role_name = "管理员" if role == "admin" else "普通用户"
            print(f"\n✅ 用户 '{username}' 创建成功 (角色: {role_name})")
            return True
    
    @staticmethod
    async def delete_user(username: str):
        """删除用户"""
        async with async_session_maker() as db:
            result = await db.execute(
                select(User).where(User.username == username)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                print(f"\n❌ 用户 '{username}' 不存在")
                return False
            
            # 不允许删除 admin 用户
            if user.username == "admin":
                print("\n❌ 不能删除默认管理员账户")
                return False
            
            await db.delete(user)
            await db.commit()
            
            print(f"\n✅ 用户 '{username}' 已删除")
            return True
    
    @staticmethod
    async def change_password(username: str, new_password: str):
        """修改用户密码"""
        async with async_session_maker() as db:
            result = await db.execute(
                select(User).where(User.username == username)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                print(f"\n❌ 用户 '{username}' 不存在")
                return False
            
            user.password_hash = hash_password(new_password)
            await db.commit()
            
            print(f"\n✅ 用户 '{username}' 密码已修改")
            return True
    
    @staticmethod
    async def change_role(username: str, new_role: str):
        """修改用户角色"""
        if new_role not in ["admin", "user"]:
            print("\n❌ 角色必须是 'admin' 或 'user'")
            return False
        
        async with async_session_maker() as db:
            result = await db.execute(
                select(User).where(User.username == username)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                print(f"\n❌ 用户 '{username}' 不存在")
                return False
            
            # 不允许修改 admin 用户的角色
            if user.username == "admin":
                print("\n❌ 不能修改默认管理员的角色")
                return False
            
            user.role = new_role
            await db.commit()
            
            role_name = "管理员" if new_role == "admin" else "普通用户"
            print(f"\n✅ 用户 '{username}' 角色已修改为: {role_name}")
            return True


def print_menu():
    """打印菜单"""
    print("\n" + "="*60)
    print("  文件分发系统 - 用户管理工具")
    print("="*60)
    print("\n请选择操作：")
    print("  1. 列出所有用户")
    print("  2. 添加新用户")
    print("  3. 删除用户")
    print("  4. 修改密码")
    print("  5. 修改角色")
    print("  0. 退出")
    print()


async def main():
    """主函数"""
    # 初始化数据库
    await init_db()
    
    manager = UserManager()
    
    while True:
        print_menu()
        choice = input("请输入选项 (0-5): ").strip()
        
        if choice == "0":
            print("\n再见！")
            break
        
        elif choice == "1":
            # 列出所有用户
            await manager.list_users()
        
        elif choice == "2":
            # 添加新用户
            print("\n--- 添加新用户 ---")
            username = input("用户名: ").strip()
            
            if not username:
                print("❌ 用户名不能为空")
                continue
            
            password = getpass.getpass("密码: ")
            password_confirm = getpass.getpass("确认密码: ")
            
            if password != password_confirm:
                print("❌ 两次密码不一致")
                continue
            
            if len(password) < 6:
                print("❌ 密码长度至少 6 位")
                continue
            
            role = input("角色 (admin/user，默认 user): ").strip().lower()
            if not role:
                role = "user"
            
            if role not in ["admin", "user"]:
                print("❌ 角色必须是 'admin' 或 'user'")
                continue
            
            await manager.add_user(username, password, role)
        
        elif choice == "3":
            # 删除用户
            print("\n--- 删除用户 ---")
            username = input("要删除的用户名: ").strip()
            
            if not username:
                print("❌ 用户名不能为空")
                continue
            
            confirm = input(f"确认删除用户 '{username}'? (yes/no): ").strip().lower()
            if confirm == "yes":
                await manager.delete_user(username)
        
        elif choice == "4":
            # 修改密码
            print("\n--- 修改密码 ---")
            username = input("用户名: ").strip()
            
            if not username:
                print("❌ 用户名不能为空")
                continue
            
            new_password = getpass.getpass("新密码: ")
            password_confirm = getpass.getpass("确认新密码: ")
            
            if new_password != password_confirm:
                print("❌ 两次密码不一致")
                continue
            
            if len(new_password) < 6:
                print("❌ 密码长度至少 6 位")
                continue
            
            await manager.change_password(username, new_password)
        
        elif choice == "5":
            # 修改角色
            print("\n--- 修改角色 ---")
            username = input("用户名: ").strip()
            
            if not username:
                print("❌ 用户名不能为空")
                continue
            
            new_role = input("新角色 (admin/user): ").strip().lower()
            
            await manager.change_role(username, new_role)
        
        else:
            print("\n❌ 无效的选项")
        
        input("\n按回车键继续...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n程序已中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        sys.exit(1)
